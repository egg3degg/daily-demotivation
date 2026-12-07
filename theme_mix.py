"""Theme-aware picking for the line bank (philosophy ~20%, work ~25%).

Used by queue refill (Instagram) and autopilot.pick (YouTube). Targets come
from config/autopilot.json theme_mix; missing keys or an empty mix leave
the old random-among-pool behaviour. A target of 0 is a hard avoid: that
theme is not picked for new fills or rebalances while any alternative exists.
"""
from __future__ import annotations

import random
from collections import Counter

import autopilot_config as apc
import captions as capmod


def targets() -> dict[str, float]:
    """Return theme -> share, including zeros (hard avoid)."""
    raw = apc.get("theme_mix") or {}
    out = {}
    for k, v in raw.items():
        if str(k).startswith("_"):
            continue
        try:
            fv = float(v)
        except (TypeError, ValueError):
            continue
        if fv >= 0:
            out[str(k)] = fv
    return out


def avoided() -> set[str]:
    return {k for k, v in targets().items() if v <= 0}


def theme_of(item: dict) -> str:
    return capmod.theme_tag(item.get("id") or item.get("qid"), item.get("text") or "", quote=item)


def _available(pool: list[dict], target_keys: list[str], avoid: set[str]) -> dict[str, list[dict]]:
    buckets: dict[str, list[dict]] = {k: [] for k in target_keys if k not in avoid}
    buckets["other"] = []
    for it in pool:
        t = theme_of(it)
        if t in avoid:
            continue
        buckets.setdefault(t if t in buckets else "other", []).append(it)
    return buckets


def needed_theme(counts: Counter, n_after: int, tgts: dict[str, float], buckets: dict[str, list[dict]]) -> str | None:
    """Return the theme with the largest deficit that still has a free line."""
    positive = {k: v for k, v in tgts.items() if v > 0}
    other_tgt = max(0.0, 1.0 - sum(positive.values()))
    deficits: list[tuple[float, str]] = []
    for theme, tgt in positive.items():
        if buckets.get(theme):
            deficits.append((tgt * n_after - counts.get(theme, 0), theme))
    if buckets.get("other"):
        other_count = sum(v for k, v in counts.items() if k not in positive)
        deficits.append((other_tgt * n_after - other_count, "other"))
    if not deficits:
        return next((k for k, v in buckets.items() if v), None)
    deficits.sort(key=lambda x: (-x[0], x[1]))
    return deficits[0][1]


def pick(pool: list[dict], key: str, scheduled: list[dict] | None = None,
         prefer_not_reel_ok: bool = False) -> dict:
    """Pick one item from pool, steering the mix of scheduled+[pick] toward theme_mix."""
    if not pool:
        raise ValueError("empty pool")
    rnd = random.Random(key)
    tgts = targets()
    avoid = avoided()
    allowed = [it for it in pool if theme_of(it) not in avoid] or list(pool)
    if not tgts:
        return rnd.choice(sorted(allowed, key=lambda x: x["id"]))
    counts: Counter = Counter(theme_of(it) for it in (scheduled or []))
    buckets = _available(allowed, list(tgts), avoid)
    theme = needed_theme(counts, len(scheduled or []) + 1, tgts, buckets)
    chosen = buckets.get(theme or "") or allowed
    if prefer_not_reel_ok:
        short = [x for x in chosen if not x.get("reel_ok")]
        # Only prefer long/non-reel lines inside 'other'. Philosophy/work must stay eligible
        # even when reel_ok is true (otherwise still reels would skip them).
        if theme == "other" and short:
            chosen = short
    return rnd.choice(sorted(chosen, key=lambda x: x["id"]))

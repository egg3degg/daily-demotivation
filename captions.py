#!/usr/bin/env python3
"""Shared caption, title, hashtag and still-reel duration helpers.

Instagram: at most 5 hashtags, no #shorts, no follow-beg, no caption questions.
YouTube: raw-line title (no #Shorts in the title); #Shorts lives in the description.
Still-reel length experiment (Asia/Calcutta slots): 09:00=5s, 14:00=9s, 20:00=7s.
Tunables (durations per slot, tag lists, CTA, caption template) come from
config/autopilot.json via autopilot_config.py; defaults reproduce the values below.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import autopilot_config as apc

ROOT = Path(__file__).resolve().parent
FOOTNOTES_PATH = ROOT / "voice" / "caption_footnotes.json"
WORK_IDS_PATH = ROOT / "voice" / "work_rebalance_2026-12-03.json"

_CAP = apc.get("captions")
CTA_LINK = _CAP["cta"]
IG_CAPTION_LIMIT = 2200
YT_TITLE_LIMIT = 100

# Experiment A: one variable (duration) assigned by clock slot.
STILL_SECONDS_BY_SLOT = {k: int(v) for k, v in apc.get("still_seconds_by_slot").items()}
STILL_VARIANT = {int(k): v for k, v in apc.get("still_variant_names").items()}
CONTROL_SECONDS = int(apc.get("control_seconds"))

# Instagram allows 5 hashtags per post (since 18 Dec 2025). Fifth tag rotates.
IG_TAG_CORE = tuple(_CAP["ig_tag_core"])
IG_MAX_HASHTAGS = min(5, int(_CAP["ig_max_hashtags"]))   # Instagram's hard cap is 5
# YouTube: 1-3 tags in the description only. #Shorts is not required in the title.
YT_TAG_CORE = tuple(_CAP["yt_tag_core"])

MONEY_WORDS = (
    "money", "rent", "salary", "pay", "payday", "bank", "yacht", "trust fund",
    "instalment", "interest", "billionaire", "budget", "paywall", "price",
    "subscription", "bill", "wallet", "mortgage", "savings", "inflation",
    "landlord", "cheque", "invoice",
)
TECH_WORDS = (
    "algorithm", "phone", "app", "chatbot", "notification", "password",
    "battery", "loading", "click", "email",
)

_FOOTNOTES = None
_WORK_IDS = None
_BANK_THEMES = None


def still_seconds_for_slot(slot: str) -> int:
    return STILL_SECONDS_BY_SLOT.get(slot, CONTROL_SECONDS)


def still_variant_for_slot(slot: str) -> str:
    secs = still_seconds_for_slot(slot)
    return STILL_VARIANT.get(secs, f"A-{secs}s")


def slot_of(planned: str) -> str:
    if "T" in (planned or ""):
        return planned.split("T", 1)[1][:5]
    return planned or ""


def load_footnotes() -> dict[str, str]:
    global _FOOTNOTES
    if _FOOTNOTES is None:
        if FOOTNOTES_PATH.exists():
            _FOOTNOTES = json.loads(FOOTNOTES_PATH.read_text())
        else:
            _FOOTNOTES = {}
    return _FOOTNOTES


def footnote_for(qid: str | None, text: str = "") -> str:
    notes = load_footnotes()
    if qid and qid in notes:
        return notes[qid].strip()
    return _CAP["default_footnote"]


def work_ids() -> set[str]:
    global _WORK_IDS
    if _WORK_IDS is None:
        if WORK_IDS_PATH.exists():
            data = json.loads(WORK_IDS_PATH.read_text())
            _WORK_IDS = set(data.get("work_ids_all") or [])
        else:
            _WORK_IDS = set()
    return _WORK_IDS


def bank_themes() -> dict[str, str]:
    """Explicit theme tags from bank.json (e.g. philosophy). Cached."""
    global _BANK_THEMES
    if _BANK_THEMES is None:
        path = ROOT / "bank.json"
        _BANK_THEMES = {}
        if path.exists():
            data = json.loads(path.read_text())
            for q in data.get("quotes") or []:
                if q.get("id") and q.get("theme"):
                    _BANK_THEMES[q["id"]] = q["theme"]
    return _BANK_THEMES


def theme_tag(qid: str | None, text: str = "", quote: dict | None = None) -> str:
    """Coarse theme for the fifth IG tag, the experiment log, and theme_mix."""
    if quote and quote.get("theme"):
        return quote["theme"]
    if qid and qid in bank_themes():
        return bank_themes()[qid]
    blob = (text or "").lower()
    if qid and qid in work_ids():
        return "work"
    if any(w in blob for w in MONEY_WORDS):
        return "money"
    if any(w in blob for w in TECH_WORDS):
        return "tech"
    return "life"


def ig_hashtags(qid: str | None, text: str, is_reel: bool) -> str:
    """2–3 relevant tags (config ig_max_hashtags, hard-capped at 5). No #shorts, no #money."""
    theme = theme_tag(qid, text)
    extra = {"work": "officehumour", "philosophy": "philosophy", "tech": "deadpan"}.get(theme)
    if not extra:
        extra = "deadpan" if is_reel else "quotes"
    tags = [t for t in list(IG_TAG_CORE) if t.lower() != "shorts"]
    if extra and extra.lower() != "shorts" and extra not in tags:
        tags.append(extra)
    return " ".join(f"#{t}" for t in tags[:IG_MAX_HASHTAGS])


def yt_hashtags(qid: str | None, text: str) -> str:
    extra = {"work": "officehumour", "philosophy": "philosophy", "tech": "deadpan"}.get(
        theme_tag(qid, text), "relatable")
    tags = [t for t in list(YT_TAG_CORE) + [extra] if t]
    # #Shorts stays in the description; cap at 3.
    return " ".join(f"#{t}" for t in tags[:3])


def youtube_title(text: str) -> str:
    """Raw searchable line. No hashtag in the title."""
    t = " ".join((text or "").split())
    if len(t) <= YT_TITLE_LIMIT:
        return t
    return t[: YT_TITLE_LIMIT - 3].rstrip() + "..."


def _hashtag_count(s: str) -> int:
    return len(re.findall(r"(?<!\w)#\w+", s or ""))



def reply_prompt_for(slot_key: str | int | None = None) -> str:
    """Return a dry, classy reply prompt on ~1 in every_n IG posts when enabled in config."""
    rp = apc.get("captions", "reply_prompts") or {}
    if not rp.get("enabled"):
        return ""
    prompts = rp.get("prompts") or []
    every_n = max(1, int(rp.get("every_n") or 3))
    if not prompts or slot_key is None:
        return ""
    if isinstance(slot_key, int):
        idx = slot_key
    else:
        # Deterministic slot index from YYYY-MM-DDTHH:MM
        import datetime as _dt
        try:
            d_s, t_s = str(slot_key).split("T", 1)
            d = _dt.date.fromisoformat(d_s)
            sl = {"09:00": 0, "14:00": 1, "20:00": 2}.get(t_s[:5], 0)
            idx = (d - _dt.date(2026, 12, 1)).days * 3 + sl
        except Exception:
            idx = sum(ord(c) for c in str(slot_key))
    if idx % every_n != 0:
        return ""
    prompt = str(prompts[(idx // every_n) % len(prompts)]).strip()
    if "?" in prompt or "follow @" in prompt.lower() or "follow for" in prompt.lower():
        return ""
    return prompt


def ig_caption(text: str, qid: str | None = None, credit: str | None = None, is_reel: bool = True, slot_key: str | int | None = None) -> str:
    footnote = footnote_for(qid, text)
    tags = ig_hashtags(qid, text, is_reel=is_reel)
    fields = {"line": text.strip(), "footnote": footnote, "cta": CTA_LINK, "tags": tags}
    parts = [str(t).format(**fields) for t in _CAP["ig_template"]]
    prompt = reply_prompt_for(slot_key)
    if prompt:
        parts.insert(max(1, len(parts) - 1), "")
        parts.insert(max(1, len(parts) - 1), prompt)
    if credit:
        parts.extend(["", f"Music: {credit}"])
    cap = re.sub(r"\n{3,}", "\n\n", "\n".join(parts)).strip()
    if _hashtag_count(cap) > 5:
        raise ValueError(f"IG caption has {_hashtag_count(cap)} hashtags (max 5)")
    if "?" in footnote or "follow @" in cap.lower():
        raise ValueError("IG caption must not contain a follow-beg or a footnote question")
    if len(cap) > IG_CAPTION_LIMIT:
        raise ValueError(f"caption is {len(cap)} chars, over Instagram's {IG_CAPTION_LIMIT} limit")
    return cap


def yt_description(text: str, qid: str | None = None, credit: str | None = None) -> str:
    footnote = footnote_for(qid, text)
    parts = [text.strip(), "", footnote, "", yt_hashtags(qid, text)]
    if credit:
        parts.extend(["", f"Music: {credit}"])
    return re.sub(r"\n{3,}", "\n\n", "\n".join(parts)).strip()


def caption_for(kind: str, text: str, title: str | None = None, qid: str | None = None, credit: str | None = None):
    """Return (description, youtube_title). Used by generate.py for the caption file."""
    yt = youtube_title(title or text)
    cap = yt_description(text, qid=qid, credit=credit)
    return cap, yt


def split_setup_punch(text: str) -> tuple[str | None, str]:
    """Split on the first sentence end so the punch can sit on its own line.

    Both parts are meant to be drawn from frame 1 (no delayed reveal).
    Returns (None, full_text) when a split would not help.
    """
    raw = (text or "").strip()
    m = re.search(r"(?<=[.!?])\s+", raw)
    if not m:
        return None, raw
    setup, punch = raw[: m.start()].strip(), raw[m.end():].strip()
    if len(setup) < 8 or len(punch) < 8:
        return None, raw
    return setup, punch


def experiment_record(planned: str, fmt: str, qid: str, text: str, seconds: int | None = None) -> dict:
    slot = slot_of(planned)
    if fmt == "still_reel":
        secs = int(seconds) if seconds else still_seconds_for_slot(slot)
        variant = still_variant_for_slot(slot)
    elif fmt == "voice_reel":
        secs = seconds
        variant = "holdout-voice"
    else:
        secs = seconds
        variant = f"other-{fmt}"
    return {
        "variant": variant,
        "seconds": secs,
        "slot": slot,
        "format": fmt,
        "caption": "C1-footnote",
        "hook": "full-line-frame1",
        "theme": theme_tag(qid, text),
    }

"""Loads config/autopilot.json (the autopilot tunables) over built-in defaults.

Every knob a review might change lives in that JSON file, so improving the
autopilot is "edit config, commit, push" with no code change. Defaults here
reproduce the behaviour from before the config existed, so a missing or
partial file never changes live output."""
from __future__ import annotations

import copy, json, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = Path(os.environ.get("AUTOPILOT_CONFIG") or ROOT / "config" / "autopilot.json")

DEFAULTS: dict = {
    "still_seconds_by_slot": {"09:00": 5, "14:00": 9, "20:00": 7},
    "still_variant_names": {"5": "A1-5s", "7": "A0-7s", "9": "A2-9s"},
    "control_seconds": 7,
    "yt_format_rotation": ["voice_reel", "music_reel", "still_reel"],
    "captions": {
        "ig_max_hashtags": 5,
        "ig_tag_core": ["demotivation", "deadpan", "relatable", "adulting"],
        "yt_tag_core": ["Shorts", "demotivation"],
        "cta": "Link in bio.",
        "default_footnote": "Filed under ordinary life.",
        "ig_template": ["{line}", "", "{footnote}", "", "{cta}", "", "{tags}"],
    },
    "watchdog": {"enabled": True, "auto_retry": True, "grace_minutes": 40, "check_duplicates": True,
                 "acknowledged_duplicates": [], "close_after_healthy_hours": 24, "stats_stale_hours": 36},
    "stats": {"enabled": True, "top_n": 5},
    "kill_rule": {"enabled": True, "auto_apply": True, "window": "h24", "min_n": 6, "plays_ratio": 0.5,
                  "min_avg_watch_s": 3.0, "killed": []},
    "theme_mix": {"philosophy": 0.20, "work": 0.25},
    "refill": {"enabled": True, "format": "still_reel", "min_days_left": 7, "target_days": 14,
               "bank_low_threshold": 20, "protect_hours": 3, "apply_duration_changes": True,
               "apply_theme_mix": True, "swap_protect_hours": 24},
}

_CACHE: dict | None = None


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load(reload: bool = False) -> dict:
    global _CACHE
    if _CACHE is None or reload:
        raw = {}
        if CONFIG_PATH.exists():
            raw = json.loads(CONFIG_PATH.read_text())
        _CACHE = _merge(DEFAULTS, raw)
    return _CACHE


def get(*keys, default=None):
    cur = load()
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def save_raw(raw: dict) -> None:
    """Write the config file (raw, not merged with defaults) and drop the cache."""
    global _CACHE
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(raw, indent=2) + "\n")
    _CACHE = None


def load_raw() -> dict:
    return json.loads(CONFIG_PATH.read_text()) if CONFIG_PATH.exists() else {}

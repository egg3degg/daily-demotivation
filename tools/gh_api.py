"""Tiny GitHub REST helper for the autopilot jobs (GITHUB_TOKEN + GITHUB_REPOSITORY from Actions).

One alert issue, labeled 'autopilot-alert', is shared by watchdog / stats / queue-refill.
GitHub emails the repo owner on issue creation and on comments."""
from __future__ import annotations

import os, re
import requests

LABEL = "autopilot-alert"
TITLE = "Autopilot alert"
API = "https://api.github.com"


def _repo() -> str:
    return os.environ.get("GITHUB_REPOSITORY") or "egg3degg/daily-demotivation"


def _headers() -> dict:
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not tok:
        raise RuntimeError("no GITHUB_TOKEN")
    return {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"}


def redact(text: str) -> str:
    return re.sub(r"(access_token|refresh_token|client_secret)=[^&\s\"']+", r"\1=REDACTED", str(text))


def req(method: str, path: str, **kw):
    r = requests.request(method, f"{API}{path}", headers=_headers(), timeout=30, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"GitHub {method} {path} -> {r.status_code}: {r.text[:300]}")
    return r.json() if r.text.strip() else {}


def runs_active(workflow_file: str) -> list[dict]:
    """Queued or in-progress runs of a workflow."""
    out = []
    for status in ("in_progress", "queued", "waiting", "pending"):
        j = req("GET", f"/repos/{_repo()}/actions/workflows/{workflow_file}/runs", params={"status": status, "per_page": 20})
        out += j.get("workflow_runs") or []
    return out


def dispatch(workflow_file: str, inputs: dict, ref: str = "main") -> None:
    req("POST", f"/repos/{_repo()}/actions/workflows/{workflow_file}/dispatches", json={"ref": ref, "inputs": inputs})


def ensure_label() -> None:
    try:
        req("GET", f"/repos/{_repo()}/labels/{LABEL}")
    except RuntimeError:
        try:
            req("POST", f"/repos/{_repo()}/labels", json={"name": LABEL, "color": "b60205",
                                                          "description": "Raised by the autopilot watchdog/stats/refill jobs"})
        except RuntimeError as e:
            print(f"label create failed: {e}")


def open_alert() -> dict | None:
    j = req("GET", f"/repos/{_repo()}/issues", params={"state": "open", "labels": LABEL, "per_page": 10})
    return j[0] if j else None


def raise_alert(source: str, lines: list[str], run_url: str | None = None) -> str | None:
    """Open the single alert issue, or add a comment to it if already open. Returns the issue URL."""
    if not lines:
        return None
    body = f"**{source}**" + (f" ([run]({run_url}))" if run_url else "") + "\n\n" + "\n".join(f"- {l}" for l in lines)
    body = redact(body)
    ensure_label()
    cur = open_alert()
    if cur:
        req("POST", f"/repos/{_repo()}/issues/{cur['number']}/comments", json={"body": body})
        return cur.get("html_url")
    j = req("POST", f"/repos/{_repo()}/issues", json={
        "title": TITLE, "labels": [LABEL],
        "body": body + "\n\n_This issue stays open while problems persist. The watchdog closes it after "
                       "a healthy stretch. Nothing is ever deleted automatically._"})
    return j.get("html_url")


def close_alert(note: str) -> None:
    cur = open_alert()
    if not cur:
        return
    req("POST", f"/repos/{_repo()}/issues/{cur['number']}/comments", json={"body": note})
    req("PATCH", f"/repos/{_repo()}/issues/{cur['number']}", json={"state": "closed"})


def run_url() -> str | None:
    if os.environ.get("GITHUB_RUN_ID"):
        return f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{_repo()}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    return None

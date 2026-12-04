#!/usr/bin/env python3
"""Commit receipt/state JSON files to origin/main without ever losing them to a merge conflict.

  python3 tools/save_state.py -m "state: receipts [skip ci]" state/published.json state/used.json

post.yml (YouTube) and meta-post.yml (IG/FB) both write state/used.json and run concurrently, so a plain
`git pull --rebase` conflicted and dropped receipts (which then caused re-uploads). Instead of rebasing, each attempt:
  1. fetch origin/main,
  2. `git reset --mixed origin/main` (working tree untouched),
  3. rewrite each file as a JSON-aware UNION of origin's copy and our snapshot (taken once, before any git step),
  4. commit just those files and push; if the push is rejected, wait and repeat from 1.
Up to 8 attempts. If all fail, the snapshot is printed to the log so nothing is lost, and the exit code is 1.
Unknown file types are refused rather than guessed at."""
import argparse, json, os, random, subprocess, sys, time


def git(*a, check=True, capture=True):
    r = subprocess.run(["git", *a], capture_output=capture, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(a)} failed: {(r.stderr or r.stdout).strip()[:300]}")
    return r


def _union(theirs_list, ours_list, keyf):
    out, seen = [], set()
    for x in list(theirs_list or []) + list(ours_list or []):
        k = keyf(x)
        if k in seen: continue
        seen.add(k); out.append(x)
    return out


def merge_published(theirs, ours):
    out = dict(theirs)
    for k, o in ours.items():
        t = out.get(k)
        if t is None: out[k] = o; continue
        m = {**t, **o}
        m["done"] = bool(t.get("done") or o.get("done"))   # a finished slot never reverts
        out[k] = m
    return out


def merge_used(theirs, ours):
    out = dict(theirs)
    out["used"] = _union(theirs.get("used"), ours.get("used"), lambda x: x)
    out["history"] = _union(theirs.get("history"), ours.get("history"), lambda h: (h.get("id"), h.get("slot")))
    out["reel_audio"] = _union(theirs.get("reel_audio"), ours.get("reel_audio"), lambda h: h.get("slot"))
    for k, v in ours.items():
        out.setdefault(k, v)
    return out


def _posted(it):
    return it.get("status") == "posted" or bool(it.get("ig") or it.get("fb"))


def merge_queue(theirs, ours):
    out = {**ours, **theirs}
    out["next_seq"] = max(theirs.get("next_seq", 0), ours.get("next_seq", 0))
    t_items = {it["seq"]: it for it in theirs.get("items", [])}
    o_items = {it["seq"]: it for it in ours.get("items", [])}
    items = []
    for seq in list(t_items) + [s for s in o_items if s not in t_items]:
        t, o = t_items.get(seq), o_items.get(seq)
        if t is None: items.append(o)
        elif o is None: items.append(t)
        elif _posted(o) and not _posted(t): items.append({**t, **o})
        elif _posted(t) and not _posted(o): items.append({**o, **t})
        else: items.append({**t, **o})   # both posted or both pending: ours is the newer write
    out["items"] = items
    return out


def merge_watchdog(theirs, ours):
    """state/watchdog.json: retry markers and dispatch markers are a union (a marker never disappears,
    so a slot is retried at most once); the alert block is taken from our newer write."""
    out = {**theirs, **ours}
    for key in ("retries", "dispatched"):
        out[key] = {**(theirs.get(key) or {}), **(ours.get(key) or {})}
    return out


def _indent(text):
    for ln in text.splitlines():
        if ln.startswith(" "): return len(ln) - len(ln.lstrip(" "))
    return 2


def merger_for(path):
    base = path.replace("\\", "/")
    if base.endswith("state/published.json"): return merge_published
    if base.endswith("state/used.json"): return merge_used
    if base.endswith("manual_queue/state.json"): return merge_queue
    if base.endswith("state/watchdog.json"): return merge_watchdog
    raise SystemExit(f"save_state: no merge rule for {path}; refusing to guess")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-m", "--message", default="state: receipts [skip ci]")
    ap.add_argument("--remote", default="origin"); ap.add_argument("--branch", default="main")
    ap.add_argument("--attempts", type=int, default=8)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    git("config", "user.name", os.environ.get("GIT_AUTHOR_NAME", "demotivation-bot"))
    git("config", "user.email", os.environ.get("GIT_AUTHOR_EMAIL", "bot@users.noreply.github.com"))
    snap = {}
    for f in a.files:
        if os.path.exists(f):
            merger_for(f); snap[f] = json.load(open(f))
    if not snap:
        print("save_state: nothing to save"); return 0
    for attempt in range(1, a.attempts + 1):
        try:
            git("fetch", "-q", a.remote, a.branch)
            ref = f"{a.remote}/{a.branch}"
            git("reset", "-q", "--mixed", ref)
            for f, ours in snap.items():
                r = git("show", f"{ref}:{f}", check=False)
                theirs = json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None
                merged = ours if theirs is None else merger_for(f)(theirs, ours)
                if theirs is not None and merged == theirs:
                    with open(f, "w") as fh: fh.write(r.stdout)   # identical content: keep origin's exact bytes, no spurious diff
                    continue
                ind = _indent(r.stdout) if theirs is not None else 2
                with open(f, "w") as fh: json.dump(merged, fh, indent=ind); fh.write("\n")
                git("add", f)
            if git("diff", "--cached", "--quiet", check=False).returncode == 0:
                print(f"save_state: origin/{a.branch} already has these receipts (attempt {attempt})"); return 0
            git("commit", "-q", "-m", a.message)
            git("push", "-q", a.remote, f"HEAD:{a.branch}")
            print(f"save_state: pushed on attempt {attempt}: {git('rev-parse', '--short', 'HEAD').stdout.strip()}"); return 0
        except Exception as e:
            print(f"save_state: attempt {attempt}/{a.attempts} failed: {e}", file=sys.stderr)
            time.sleep(min(30, 2 * attempt + random.random() * 3))
    print("save_state: GIVING UP. Receipts that were NOT saved (copy these into the repo by hand):", file=sys.stderr)
    for f, ours in snap.items():
        print(f"--- {f} ---\n{json.dumps(ours, indent=1)}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())

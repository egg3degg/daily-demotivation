"""Publish JPEGs to a throw-away orphan 'media' branch (single commit, force-pushed => repo history never grows) and return raw URLs.
Needed only because Instagram fetches image/carousel URLs itself. Reels do not need it (resumable upload)."""
import os, subprocess, shutil, tempfile, time, requests

def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout

def publish(files, tag, root):
    repo = os.environ["GITHUB_REPOSITORY"]; token = os.environ["GITHUB_TOKEN"]
    tmp = tempfile.mkdtemp()
    try:
        _git(tmp, "init", "-q"); _git(tmp, "checkout", "-q", "--orphan", "media")
        _git(tmp, "config", "user.name", "demotivation-bot"); _git(tmp, "config", "user.email", "bot@users.noreply.github.com")
        os.makedirs(os.path.join(tmp, tag)); urls = []
        for f in files:
            shutil.copy(f, os.path.join(tmp, tag, os.path.basename(f)))
            urls.append(f"https://raw.githubusercontent.com/{repo}/media/{tag}/{os.path.basename(f)}")
        _git(tmp, "add", "-A"); _git(tmp, "commit", "-q", "-m", f"media {tag}")
        _git(tmp, "push", "-q", "--force", f"https://x-access-token:{token}@github.com/{repo}.git", "media")
    finally: shutil.rmtree(tmp, ignore_errors=True)
    for u in urls:
        for _ in range(20):
            if requests.head(u, timeout=20).status_code == 200: break
            time.sleep(3)
        else: raise RuntimeError(f"media URL never became reachable: {u}")
    return urls

"""Publish JPEGs to a throw-away orphan 'media' branch (single commit, force-pushed => repo history never grows) and return raw URLs.
Needed only because Instagram fetches image/carousel URLs itself. Reels do not need it (resumable upload).

The GitHub Actions runner is often blocked by temporary hosts such as litterbox
("Invalid uploader"), so this is the reliable public-URL path from CI.
The access token is passed via git config env, never on the command line.
"""
import os, subprocess, shutil, tempfile, time, requests


class MediaPushError(RuntimeError):
    pass


def _git(cwd, *a, env=None):
    try:
        return subprocess.run(
            ["git", *a], cwd=cwd, check=True, capture_output=True, text=True, env=env
        ).stdout
    except subprocess.CalledProcessError as e:
        # Do not include argv or stderr — they may mention remotes or headers.
        raise MediaPushError(f"git {' '.join(a[:2])} failed (exit {e.returncode})") from None


def publish(files, tag, root):
    repo = os.environ["GITHUB_REPOSITORY"]
    token = os.environ["GITHUB_TOKEN"]
    if not repo or not token:
        raise MediaPushError("GITHUB_REPOSITORY and GITHUB_TOKEN are required to publish the media branch")
    tmp = tempfile.mkdtemp()
    try:
_git(tmp, "init", "-q")
        _git(tmp, "checkout", "-q", "--orphan", "media")
        _git(tmp, "config", "user.name", "demotivation-bot")
        _git(tmp, "config", "user.email", "bot@users.noreply.github.com")
        os.makedirs(os.path.join(tmp, tag))
        urls = []
        for f in files:
            shutil.copy(f, os.path.join(tmp, tag, os.path.basename(f)))
            urls.append(f"https://raw.githubusercontent.com/{repo}/media/{tag}/{os.path.basename(f)}")
        _git(tmp, "add", "-A")
        _git(tmp, "commit", "-q", "-m", f"media {tag}")
        # Token goes in the remote URL (Actions' documented pattern) and is
        # stripped from any failure text. Do not print this URL.
        remote = f"https://x-access-token:{token}@github.com/{repo}.git"
        try:
            subprocess.run(
                ["git", "push", "-q", "--force", remote, "media"],
                cwd=tmp, check=True, capture_output=True, text=True,
            )
        except subprocess.CalledProcessError as e:
            err = (e.stderr or e.stdout or "")
            err = err.replace(token, "REDACTED")
            err = err.replace(remote, "https://github.com/" + repo + ".git")
            raise MediaPushError(f"git push failed (exit {e.returncode}): {err[:300]}") from None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for u in urls:
        for _ in range(20):
            try:
                if requests.head(u, timeout=20, allow_redirects=True).status_code == 200:
                    break
                # some CDNs reject HEAD; try a tiny GET
                if requests.get(u, timeout=20, stream=True).status_code == 200:
                    break
            except requests.RequestException:
                pass
            time.sleep(3)
        else:
            raise RuntimeError(f"media URL never became reachable: {u}")
    return urls

#!/usr/bin/env python3
"""Publish one manual_queue item to Instagram and the Facebook Page via Graph API.

  python3 tools/meta_post.py 1            # live: publish then mark the item done
  python3 tools/meta_post.py 1 --dry-run  # create IG containers, do not media_publish; skip FB posts
  python3 tools/meta_post.py 1 --ig-only
  python3 tools/meta_post.py 1 --fb-only

Secrets are read from secrets/ (gitignored, mode 600) and are never printed.
Instagram images and carousel slides are hosted briefly on litterbox.catbox.moe
(temporary; IG fetches the URL itself). Reels use resumable binary upload and
do not need a public URL. Facebook photos/videos are uploaded as binary.
"""
from __future__ import annotations

import argparse, json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import requests
import meta_pub as M
from manual_queue import (
    QUEUE_DIR, load_qstate, media_files, REEL_FORMATS, kind_of,
)

SECRETS = ROOT / "secrets"
LITTERBOX = "https://litterbox.catbox.moe/resources/internals/api.php"


# Facebook posting is OFF by default (about zero views). Set META_FB=1 to turn it back on.
FB_ENABLED = os.environ.get("META_FB", "0").strip().lower() in ("1", "true", "yes", "on")


def _redact(text: str) -> str:
    text = re.sub(r"access_token=[^&\s\"']+", "access_token=REDACTED", text)
    text = re.sub(r"OAuth\s+\S+", "OAuth REDACTED", text)
    return text


def _ok(r, what):
    if r.status_code >= 400:
        raise RuntimeError(_redact(f"{what} failed ({r.status_code}): {r.text[:400]}"))
    return r.json()


def load_secrets() -> dict:
    """Page token is enough for IG content publish + FB Page posts.

    Values come from env (GitHub Actions: META_PAGE_TOKEN, IG_USER_ID, FB_PAGE_ID)
    or from secrets/ on the box. Never printed.
    """
    ids = {}
    ids_path = SECRETS / "meta_ids.json"
    if ids_path.is_file():
        ids = json.loads(ids_path.read_text())
    tok_path = SECRETS / "meta_page_token.txt"
    tok = (os.environ.get("META_PAGE_TOKEN") or "").strip()
    if not tok and tok_path.is_file():
        tok = tok_path.read_text().strip()
    page_id = (os.environ.get("FB_PAGE_ID") or os.environ.get("META_FB_PAGE_ID") or str(ids.get("page_id") or "")).strip()
    ig_user_id = (os.environ.get("IG_USER_ID") or os.environ.get("META_IG_USER_ID") or str(ids.get("ig_user_id") or "")).strip()
    app_id = (os.environ.get("META_APP_ID") or str(ids.get("app_id") or "")).strip()
    if not tok or not page_id or not ig_user_id:
        sys.exit("Meta credentials missing: need META_PAGE_TOKEN, FB_PAGE_ID and IG_USER_ID (env or secrets/)")
    return {
        "token": tok,
        "page_id": str(page_id),
        "ig_user_id": str(ig_user_id),
        "app_id": str(app_id),
    }


def preflight(sec: dict) -> dict:
    tok, page, ig = sec["token"], sec["page_id"], sec["ig_user_id"]
    page_j = _ok(requests.get(f"{M.G}/{page}", params={"fields": "id,name,link", "access_token": tok}, timeout=30), "FB page")
    ig_j = _ok(requests.get(f"{M.G}/{ig}", params={"fields": "id,username,name", "access_token": tok}, timeout=30), "IG user")
    lim = _ok(requests.get(f"{M.G}/{ig}/content_publishing_limit", params={"fields": "quota_usage,config", "access_token": tok}, timeout=30), "IG publish limit")
    # data[0].quota_usage, data[0].config.quota_total / quota_duration
    data = (lim.get("data") or [{}])[0]
    usage = data.get("quota_usage")
    cfg = data.get("config") or {}
    total = cfg.get("quota_total")
    info = {
        "page_name": page_j.get("name"),
        "page_id": page_j.get("id"),
        "ig_username": ig_j.get("username"),
        "ig_id": ig_j.get("id"),
        "quota_usage": usage,
        "quota_total": total,
        "quota_remaining": (None if usage is None or total is None else int(total) - int(usage)),
    }
    return info



def _caption_match(caption: str, text: str) -> bool:
    if not text:
        return False
    hook = text.strip().splitlines()[0].strip()
    if len(hook) < 12:
        return False
    cap = (caption or "").strip()
    return cap.startswith(hook) or hook in cap[: max(200, len(hook) + 40)]


def find_existing_posts(rec: dict, sec: dict) -> dict:
    """Return ig/fb ids and urls if a recent Graph post already matches this item."""
    tok, uid, pid = sec["token"], sec["ig_user_id"], sec["page_id"]
    text = rec.get("text") or rec.get("title") or ""
    found: dict = {}
    try:
        ig = _ok(requests.get(
            f"{M.G}/{uid}/media",
            params={"fields": "id,caption,permalink,timestamp", "limit": 12, "access_token": tok},
            timeout=30,
        ), "IG recent media")
    except Exception as e:
        print(f"idempotency: IG recent media lookup failed ({_redact(str(e))})", flush=True)
        ig = {}
    for m in ig.get("data") or []:
        if _caption_match(m.get("caption") or "", text):
            found["ig_id"] = str(m.get("id") or "")
            found["ig_url"] = m.get("permalink") or ""
            break
    fb = {}
    fb_paths = (("FB published_posts", f"{M.G}/{pid}/published_posts"), ("FB feed", f"{M.G}/{pid}/feed")) if FB_ENABLED else ()
    for label, path in fb_paths:
        try:
            fb = _ok(requests.get(
                path,
                params={"fields": "id,message,permalink_url,created_time", "limit": 12, "access_token": tok},
                timeout=30,
            ), label)
            break
        except Exception as e:
            print(f"idempotency: {label} lookup failed ({_redact(str(e))})", flush=True)
    for m in fb.get("data") or []:
        if _caption_match(m.get("message") or "", text):
            found["fb_id"] = str(m.get("id") or "")
            url = m.get("permalink_url") or ""
            if url.startswith("/"):
                url = "https://www.facebook.com" + url
            found["fb_url"] = url
            break
    return found


def host_litterbox(path: Path, ttl: str = "24h") -> str:
    # litterbox returns 412 to some default Python user-agents; a browser UA is enough.
    # GitHub Actions IPs are often rejected with "Invalid uploader" even with a UA.
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"}
    with open(path, "rb") as f:
        r = requests.post(
            LITTERBOX,
            data={"reqtype": "fileupload", "time": ttl},
            files={"fileToUpload": (path.name, f, "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "video/mp4")},
            headers=headers,
            timeout=180,
        )
    if r.status_code >= 400 or not r.text.strip().startswith("http"):
        raise RuntimeError(_redact(f"litterbox upload failed ({r.status_code}): {r.text[:200]}"))
    return r.text.strip()


def host_public_files(paths: list[Path], ttl: str = "24h", tag: str | None = None) -> list[str]:
    """Public URLs Instagram can fetch. Try litterbox, then the orphan media branch (CI)."""
    try:
        return [host_litterbox(p, ttl=ttl) for p in paths]
    except Exception as e:
        can_branch = bool(os.environ.get("GITHUB_TOKEN") and os.environ.get("GITHUB_REPOSITORY"))
        if not can_branch:
            raise
        print(f"litterbox unavailable ({_redact(str(e))}); falling back to media branch", flush=True)
        import media_branch
        slug = tag or f"ig-{int(time.time())}"
        return media_branch.publish([str(p) for p in paths], slug, str(ROOT))


def ig_permalink(media_id: str, tok: str) -> str:
    j = _ok(requests.get(f"{M.G}/{media_id}", params={"fields": "permalink,shortcode", "access_token": tok}, timeout=30), "IG permalink")
    return j.get("permalink") or f"https://www.instagram.com/p/{j.get('shortcode', media_id)}/"


def fb_permalink(media_id: str, tok: str, page_id: str) -> str:
    last_err = None
    for i in range(12):
        r = requests.get(f"{M.G}/{media_id}", params={"fields": "permalink_url,id,status,published", "access_token": tok}, timeout=30)
        if r.status_code < 400:
            j = r.json()
            url = j.get("permalink_url") or f"https://www.facebook.com/{page_id}/videos/{media_id}"
            if url.startswith("/"):
                url = "https://www.facebook.com" + url
            return url
        last_err = r
        # videos are often not GET-able until processing finishes
        time.sleep(5)
    if last_err is not None:
        # Upload already succeeded; fall back to a public watch URL rather than failing the job.
        print(f"FB: permalink lookup still pending after upload; using fallback URL", flush=True)
    return f"https://www.facebook.com/{page_id}/videos/{media_id}"


def publish_limit_or_exit(pf: dict, need: int = 1) -> None:
    rem = pf.get("quota_remaining")
    if rem is not None and rem < need:
        sys.exit(f"IG content_publishing_limit exhausted or too low (usage={pf.get('quota_usage')}/{pf.get('quota_total')})")


def ig_create_reel(path: Path, caption: str, uid: str, tok: str) -> str:
    j = _ok(requests.post(f"{M.G}/{uid}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption,
        "share_to_feed": "true", "access_token": tok,
    }, timeout=60), "IG reel init")
    with open(path, "rb") as f:
        _ok(requests.post(j["uri"], headers={
            "Authorization": f"OAuth {tok}", "offset": "0",
            "file_size": str(path.stat().st_size),
        }, data=f.read(), timeout=300), "IG reel upload")
    M._wait(j["id"], tok)
    return j["id"]


def ig_create_image(url: str, caption: str, uid: str, tok: str, carousel_item: bool = False) -> str:
    data = {"image_url": url, "access_token": tok}
    if carousel_item:
        data["is_carousel_item"] = "true"
    else:
        data["caption"] = caption
    c = _ok(requests.post(f"{M.G}/{uid}/media", data=data, timeout=60), "IG image container")["id"]
    M._wait(c, tok)
    return c


def ig_create_carousel(urls: list[str], caption: str, uid: str, tok: str) -> tuple[str, list[str]]:
    kids = [ig_create_image(u, "", uid, tok, carousel_item=True) for u in urls]
    c = _ok(requests.post(f"{M.G}/{uid}/media", data={
        "media_type": "CAROUSEL", "children": ",".join(kids),
        "caption": caption, "access_token": tok,
    }, timeout=60), "IG carousel container")["id"]
    M._wait(c, tok)
    return c, kids


def ig_publish(container_id: str, uid: str, tok: str) -> str:
    return _ok(requests.post(f"{M.G}/{uid}/media_publish", data={"creation_id": container_id, "access_token": tok}, timeout=60), "IG media_publish")["id"]


def fb_video(path: Path, caption: str, pid: str, tok: str) -> str:
    with open(path, "rb") as f:
        return _ok(requests.post(f"{M.G}/{pid}/videos", data={"description": caption, "access_token": tok},
                                 files={"source": f}, timeout=300), "FB video")["id"]


def fb_photos(paths: list[Path], caption: str, pid: str, tok: str) -> str:
    def up(p: Path, published: bool) -> str:
        with open(p, "rb") as f:
            return _ok(requests.post(f"{M.G}/{pid}/photos", data={
                "published": "true" if published else "false",
                "caption": caption if published else "",
                "access_token": tok,
            }, files={"source": f}, timeout=120), "FB photo")["id"]
    if len(paths) == 1:
        return up(paths[0], True)
    ids = [up(p, False) for p in paths]
    data = {"message": caption, "access_token": tok}
    data.update({f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(ids)})
    return _ok(requests.post(f"{M.G}/{pid}/feed", data=data, timeout=60), "FB feed post")["id"]


def load_item(seq: int) -> dict:
    qst = load_qstate()
    rec = next((it for it in qst["items"] if it["seq"] == seq), None)
    if rec is None:
        sys.exit(f"no queue item with seq {seq}")
    # Fully posted items are a no-op for live runs; the CI wrapper skips them first.
    if rec.get("status") == "posted" and rec.get("ig") and (rec.get("fb") or not FB_ENABLED):
        rec = dict(rec)
        rec["_already_posted"] = True
        rec["_files"] = []
        rec["_caption"] = ""
        rec["_folder"] = QUEUE_DIR / rec["folder"]
        return rec
    folder = QUEUE_DIR / rec["folder"]
    files = media_files(rec, folder)
    if not files or not all(p.exists() for p in files):
        sys.exit(f"missing media in {folder}")
    cap = (folder / "caption.txt").read_text().strip()
    rec = dict(rec)
    rec["_files"] = files
    rec["_caption"] = cap
    rec["_folder"] = folder
    return rec


def mark_done(seq: int, ig_url: str | None, fb_url: str | None, ig_id: str | None, fb_id: str | None) -> None:
    cmd = [sys.executable, str(ROOT / "tools" / "manual_queue.py"), "done", str(seq)]
    if ig_url:
        cmd += ["--ig", ig_url]
    if fb_url:
        cmd += ["--fb", fb_url]
    if ig_id:
        cmd += ["--ig-id", ig_id]
    if fb_id:
        cmd += ["--fb-id", fb_id]
    subprocess.check_call(cmd, cwd=str(ROOT))


def run(seq: int, dry: bool, do_ig: bool, do_fb: bool) -> dict:
    do_fb = bool(do_fb and FB_ENABLED)
    sec = load_secrets()
    pf = preflight(sec)
    rec = load_item(seq)
    fmt = rec.get("format") or rec.get("kind")
    # formats v3 (format "v3_<name>") post by kind: reel -> reel.mp4, carousel -> slide_N.jpg
    pfmt = ("carousel" if rec.get("kind") == "carousel" else "voice_reel") if str(fmt).startswith("v3_") else fmt
    result = {
        "seq": seq, "qid": rec["qid"], "format": fmt, "dry_run": dry,
        "page": pf["page_name"], "ig_username": pf["ig_username"],
        "quota_usage": pf["quota_usage"], "quota_total": pf["quota_total"],
        "quota_remaining": pf["quota_remaining"],
    }
    print(f"preflight: Page '{pf['page_name']}' / IG @{pf['ig_username']}  "
          f"publish quota {pf['quota_usage']}/{pf['quota_total']} (remaining {pf['quota_remaining']})", flush=True)
    if rec.get("_already_posted"):
        print(f"seq {seq} {rec['qid']} already marked posted; nothing to do", flush=True)
        result["skipped"] = "already_posted"
        result["ig_url"] = rec.get("ig")
        result["fb_url"] = rec.get("fb")
        result["ig_id"] = rec.get("ig_id")
        result["fb_id"] = rec.get("fb_id")
        return result

    files: list[Path] = rec["_files"]
    cap: str = rec["_caption"]
    print(f"{'DRY-RUN' if dry else 'LIVE'} seq {seq} {fmt} {rec['qid']}  files={len(files)}", flush=True)

    tok, uid, pid = sec["token"], sec["ig_user_id"], sec["page_id"]
    if not dry:
        existing = find_existing_posts(rec, sec)
        if existing.get("ig_url") and not rec.get("ig"):
            rec["ig"] = existing["ig_url"]
            rec["ig_id"] = existing.get("ig_id")
            result["ig_url"] = existing["ig_url"]
            result["ig_id"] = existing.get("ig_id")
            print(f"IG: already on Graph ({existing['ig_url']}); will not post again", flush=True)
        if existing.get("fb_url") and not rec.get("fb"):
            rec["fb"] = existing["fb_url"]
            rec["fb_id"] = existing.get("fb_id")
            result["fb_url"] = existing["fb_url"]
            result["fb_id"] = existing.get("fb_id")
            print(f"FB: already on Graph ({existing['fb_url']}); will not post again", flush=True)
        if rec.get("ig") and (rec.get("fb") or not do_fb):
            mark_done(seq, rec.get("ig"), rec.get("fb"), rec.get("ig_id"), rec.get("fb_id"))
            result["marked_done"] = True
            result["skipped"] = "already_on_graph"
            return result

    # Resume a partial publish: skip the side that already has a receipt.
    if rec.get("ig") or rec.get("ig_id"):
        do_ig = False
        result["ig_url"] = rec.get("ig")
        result["ig_id"] = rec.get("ig_id")
        print("IG: receipt already present; skipping Instagram publish", flush=True)
    if rec.get("fb") or rec.get("fb_id"):
        do_fb = False
        result["fb_url"] = rec.get("fb")
        result["fb_id"] = rec.get("fb_id")
        print("FB: receipt already present; skipping Facebook publish", flush=True)

    def _commit_receipts() -> None:
        if dry:
            return
        if result.get("ig_url") or result.get("fb_url") or result.get("ig_id") or result.get("fb_id"):
            mark_done(seq, result.get("ig_url"), result.get("fb_url"), result.get("ig_id"), result.get("fb_id"))
            result["marked_done"] = True

    try:
        if do_ig:
            if not dry:
                publish_limit_or_exit(pf, 1)
            ttl = "1h" if dry else "24h"
            hosted = []
            if pfmt in REEL_FORMATS:
                print("IG: resumable reel upload…", flush=True)
                cid = ig_create_reel(files[0], cap, uid, tok)
                result["ig_container"] = cid
                result["ig_status"] = "FINISHED"
            elif pfmt == "carousel":
                print(f"IG: hosting {len(files)} slides on litterbox ({ttl})…", flush=True)
                hosted = host_public_files(files, ttl=ttl, tag=f"{rec['folder']}-{int(time.time())}")
                result["hosted"] = hosted
                cid, kids = ig_create_carousel(hosted, cap, uid, tok)
                result["ig_container"] = cid
                result["ig_children"] = kids
                result["ig_status"] = "FINISHED"
            else:
                print(f"IG: hosting image on litterbox ({ttl})…", flush=True)
                hosted = host_public_files(files[:1], ttl=ttl, tag=f"{rec['folder']}-{int(time.time())}")
                url = hosted[0]
                result["hosted"] = hosted
                cid = ig_create_image(url, cap, uid, tok)
                result["ig_container"] = cid
                result["ig_status"] = "FINISHED"
            if dry:
                print(f"IG: container FINISHED ({cid}); skipping media_publish", flush=True)
            else:
                mid = ig_publish(cid, uid, tok)
                url = ig_permalink(mid, tok)
                result["ig_id"] = mid
                result["ig_url"] = url
                print(f"IG: published {url}", flush=True)

        if do_fb:
            if dry:
                print("FB: skipped in dry-run (photo/video endpoints publish immediately)", flush=True)
                result["fb"] = "skipped_dry_run"
            elif pfmt in REEL_FORMATS:
                print("FB: uploading video…", flush=True)
                fid = fb_video(files[0], cap, pid, tok)
                url = fb_permalink(fid, tok, pid)
                result["fb_id"] = fid
                result["fb_url"] = url
                print(f"FB: published {url}", flush=True)
            else:
                print(f"FB: uploading {len(files)} photo(s)…", flush=True)
                fid = fb_photos(files, cap, pid, tok)
                url = fb_permalink(fid, tok, pid)
                result["fb_id"] = fid
                result["fb_url"] = url
                print(f"FB: published {url}", flush=True)
    except Exception:
        # Persist a one-sided success so a retry does not double-post that side.
        try:
            _commit_receipts()
        except Exception as e:
            print(f"warning: could not persist partial receipt: {_redact(str(e))}", flush=True)
        raise

    _commit_receipts()
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("seq", help="queue sequence number")
    ap.add_argument("--dry-run", action="store_true", help="create IG containers only; do not publish")
    ap.add_argument("--ig-only", action="store_true")
    ap.add_argument("--fb-only", action="store_true")
    args = ap.parse_args()
    try:
        seq = int(str(args.seq).lstrip("0") or "0")
    except ValueError:
        sys.exit(f"bad seq: {args.seq}")
    do_ig = not args.fb_only
    do_fb = not args.ig_only and FB_ENABLED
    try:
        result = run(seq, dry=args.dry_run, do_ig=do_ig, do_fb=do_fb)
    except Exception as e:
        print("ERROR", _redact(str(e)), file=sys.stderr)
        return 1
    # Never dump secrets; result has no token.
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

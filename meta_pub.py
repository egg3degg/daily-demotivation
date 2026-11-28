"""Instagram + Facebook Page publishing through the Facebook-Login path with a PERMANENT Page token.
Ported from my-youtube-bot meta_publisher.py (resumable binary upload for Reels, so videos need NO public URL) and
meta_token_manager.py (long-lived user token -> never-expiring Page token). Updated Graph version v20.0 (expired 2026-09-24) -> v25.0.
Secrets (env): META_PAGE_TOKEN, IG_USER_ID, FB_PAGE_ID.  Images/carousels need a public JPEG URL (IG fetches it): see media_branch.py."""
import os, time, json, requests
V = os.environ.get("META_GRAPH_VERSION", "v25.0")
G = f"https://graph.facebook.com/{V}"

def _ok(r, what):
    if r.status_code >= 400: raise RuntimeError(f"{what} failed ({r.status_code}): {r.text[:300]}")
    return r.json()

def _wait(cid, tok, tries=40):
    for _ in range(tries):
        s = _ok(requests.get(f"{G}/{cid}", params={"fields": "status_code", "access_token": tok}, timeout=60), "IG status").get("status_code")
        if s == "FINISHED": return
        if s in ("ERROR", "EXPIRED"): raise RuntimeError(f"IG container {cid} -> {s}")
        time.sleep(6)
    raise RuntimeError("IG container timed out")

def ig_reel(path, caption, uid, tok):
    j = _ok(requests.post(f"{G}/{uid}/media", data={"media_type": "REELS", "upload_type": "resumable", "caption": caption, "share_to_feed": "true", "access_token": tok}, timeout=60), "IG reel init")
    with open(path, "rb") as f:
        _ok(requests.post(j["uri"], headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(os.path.getsize(path))}, data=f.read(), timeout=300), "IG reel upload")
    _wait(j["id"], tok)
    return _ok(requests.post(f"{G}/{uid}/media_publish", data={"creation_id": j["id"], "access_token": tok}, timeout=60), "IG publish")["id"]

def ig_image(url, caption, uid, tok):
    c = _ok(requests.post(f"{G}/{uid}/media", data={"image_url": url, "caption": caption, "access_token": tok}, timeout=60), "IG image")["id"]
    _wait(c, tok)
    return _ok(requests.post(f"{G}/{uid}/media_publish", data={"creation_id": c, "access_token": tok}, timeout=60), "IG publish")["id"]

def ig_carousel(urls, caption, uid, tok):
    kids = [_ok(requests.post(f"{G}/{uid}/media", data={"image_url": u, "is_carousel_item": "true", "access_token": tok}, timeout=60), "IG slide")["id"] for u in urls]
    for k in kids: _wait(k, tok)
    c = _ok(requests.post(f"{G}/{uid}/media", data={"media_type": "CAROUSEL", "children": ",".join(kids), "caption": caption, "access_token": tok}, timeout=60), "IG carousel")["id"]
    _wait(c, tok)
    return _ok(requests.post(f"{G}/{uid}/media_publish", data={"creation_id": c, "access_token": tok}, timeout=60), "IG publish")["id"]

def fb_reel(path, caption, pid, tok):
    j = _ok(requests.post(f"{G}/{pid}/video_reels", data={"upload_phase": "start", "access_token": tok}, timeout=60), "FB reel init")
    with open(path, "rb") as f:
        _ok(requests.post(j["upload_url"], headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(os.path.getsize(path))}, data=f.read(), timeout=300), "FB reel upload")
    _ok(requests.post(f"{G}/{pid}/video_reels", data={"upload_phase": "finish", "video_id": j["video_id"], "video_state": "PUBLISHED", "description": caption, "access_token": tok}, timeout=60), "FB reel publish")
    return j["video_id"]

def fb_photos(paths, caption, pid, tok):
    """Binary upload (no public URL needed). One photo -> published photo post; many -> multi-photo post."""
    def up(p, published):
        with open(p, "rb") as f:
            return _ok(requests.post(f"{G}/{pid}/photos", data={"published": str(published).lower(), "caption": caption if published else "", "access_token": tok}, files={"source": f}, timeout=120), "FB photo")["id"]
    if len(paths) == 1: return up(paths[0], True)
    ids = [up(p, False) for p in paths]
    data = {"message": caption, "access_token": tok}
    data.update({f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(ids)})
    return _ok(requests.post(f"{G}/{pid}/feed", data=data, timeout=60), "FB feed post")["id"]

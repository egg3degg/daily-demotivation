"""Robust YouTube Shorts upload. Ported/hardened from my-youtube-bot youtube_uploader.py:
 - refresh-token Credentials, with an explicit refresh + clear message on invalid_grant (OAuth consent screen in 'Testing' => 7-day expiry)
 - channel identity guard (fail closed) so the video can never land on Life Is Wild / another channel
 - resumable upload with chunk retry + backoff
 - post-upload readback of privacyStatus (catches the 'forced private' failure mode his bot once had)
Secrets (env): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.  Guard: YT_EXPECTED_CHANNEL_ID (default below)."""
import os, time, random
EXPECTED = os.environ.get("YT_EXPECTED_CHANNEL_ID", "UCZoeHFfTtc_xcLTl-ljNfXQ")   # @thedailydemotivation

def _service():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google.auth.exceptions import RefreshError
    from googleapiclient.discovery import build
    cr = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                     client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    try: cr.refresh(Request())
    except RefreshError as e:
        raise RuntimeError("YouTube refresh failed (invalid_grant?). Re-run consent; make sure the OAuth consent screen is 'In production', "
                           f"not 'Testing' (7-day tokens). Detail: {str(e)[:120]}")
    return build("youtube", "v3", credentials=cr, cache_discovery=False)

def verify_channel(yt):
    items = yt.channels().list(part="id,snippet", mine=True).execute().get("items", [])
    ids = [i["id"] for i in items]
    if EXPECTED not in ids:
        raise RuntimeError(f"Channel guard: token's channel(s) {ids} do not include expected {EXPECTED}. Upload aborted.")

def upload_short(path, title, description, tags=None):
    from googleapiclient.http import MediaFileUpload
    from googleapiclient.errors import HttpError
    yt = _service(); verify_channel(yt)
    body = {"snippet": {"title": title[:100], "description": description[:4900], "categoryId": "23",
                        "tags": tags or ["demotivation", "shorts", "humor", "relatable"]},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(path, mimetype="video/mp4", chunksize=1024 * 1024, resumable=True))
    resp, tries = None, 0
    while resp is None:
        try: _, resp = req.next_chunk()
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and tries < 6:
                tries += 1; time.sleep(min(60, 2 ** tries + random.random())); continue
            raise
    vid = resp["id"]
    st = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
    if st.get("privacyStatus") != "public":
        print(f"WARNING: YouTube set privacyStatus={st.get('privacyStatus')} for {vid}; check Studio (copyright/audit/channel settings).")
    return vid, st.get("privacyStatus")


def find_recent_upload(title, hours=48):
    """Return the id of a video on OUR channel uploaded in the last `hours` with the same title, else None.
    Last-line idempotency guard: catches an upload whose receipt was lost. Costs ~3 quota units (channel + playlist reads).
    If the lookup itself fails we warn and return None (receipts are the primary guard; blocking would risk a missed post)."""
    import datetime as dt
    try:
        yt = _service(); verify_channel(yt)
        uploads = "UU" + EXPECTED[2:]            # a channel's uploads playlist is its id with UC -> UU
        items = yt.playlistItems().list(part="snippet,contentDetails", playlistId=uploads, maxResults=30).execute().get("items", [])
    except Exception as e:
        print(f"WARNING: recent-uploads lookup failed ({type(e).__name__}: {str(e)[:160]}); relying on receipts only")
        return None
    want = " ".join(title[:100].split()).lower()
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours)
    for it in items:
        sn = it.get("snippet", {})
        try: when = dt.datetime.fromisoformat((it.get("contentDetails", {}).get("videoPublishedAt") or sn.get("publishedAt")).replace("Z", "+00:00"))
        except Exception: continue
        if when >= cutoff and " ".join((sn.get("title") or "").split()).lower() == want:
            return it.get("contentDetails", {}).get("videoId") or sn.get("resourceId", {}).get("videoId")
    return None

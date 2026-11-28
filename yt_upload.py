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

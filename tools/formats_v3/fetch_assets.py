"""Download the free, licence-safe stock assets used by formats v3 (Wikimedia Commons, no API key).
Every asset is CC0 / public domain; see tools/formats_v3/CREDITS.md. Usage: python tools/formats_v3/fetch_assets.py [cache_dir]"""
import json, os, subprocess, sys, time, urllib.parse, urllib.request
UA = "daily-demotivation-formats-v3/1.0 (https://github.com/egg3degg/daily-demotivation)"
# key -> (Commons file title, width for still thumbnails or None for original video)
ASSETS = {
    "clock":        ("File:Clock by Veo 2.webm", None),                                        # Public domain
    "rain":         ("File:Raindrops against the window in the night city, Las Palmas.webm", None),  # CC0
    "sunrise":      ("File:Sunrise over Sheep Mountain.jpg", 2000),                            # Public domain
    "climber":      ("File:Climber on Mt. Shasta (34482822103).jpg", 2000),                    # Public domain
    "summit":       ("File:Hida Mountains, Japan.jpg", 1920),                                  # CC0
    "meeting":      ("File:Cramped meeting room (Unsplash).jpg", 2000),                        # CC0
    "meeting_quiet":("File:Quiet meeting room (Unsplash).jpg", 2000),                          # CC0
    # 13 Dec banks: more clips (CC0 / PD) and Unsplash-on-Commons photos (CC0)
    "bus_night":    ("File:92A Kaisermühlen-VIC.webm", None),
    "clouds":       ("File:Moving clouds timelapse 1152x694x10fps.ogv", None),
    "sunset":       ("File:Sunset Near Hidden Valley timelapse (40734114682).webm", None),
    "road":         ("File:Foggy fall road (Unsplash).jpg", 2000),
    "waves":        ("File:Big ocean surf wave (Unsplash).jpg", 2000),
    "lake":         ("File:Clouds mirrored in a mountain lake (Unsplash).jpg", 2000),
    "sofa":         ("File:Bookshelf and blue couch (Unsplash).jpg", 2000),
    "forest":       ("File:A black forest walk (Unsplash).jpg", 2000),
    "lighthouse":   ("File:Distant lighthouse (Unsplash).jpg", 2000),
    "bird":         ("File:Bird of Prey (Unsplash).jpg", 2000),
    "stars":        ("File:Golden Night Milky Way (Unsplash).jpg", 2000),
    "waterfall":    ("File:Frothy waterfall in Iceland (Unsplash).jpg", 2000),
    "bedroom":      ("File:Hotel bedroom windows (Unsplash).jpg", 2000),
    "canoe":        ("File:Canoeing in Saint Croix River (Unsplash).jpg", 2000),
    "bridge":       ("File:Bridge Over Calm Waters (Unsplash).jpg", 2000),
    "tree":         ("File:A lonely tree in the field (Unsplash).jpg", 2000),
    "traffic":      ("File:Traffic jam in Bangkok (Unsplash).jpg", 2000),
    "fridge":       ("File:Beautiful magnets on a vintage fridge (Unsplash).jpg", 2000),
    "sink":         ("File:Catt Liu 2014-10-12 (Unsplash hQOHDAibf6A).jpg", 2000),
    "desk":         ("File:Desktop after work (Unsplash).jpg", 2000),
    "open_office":  ("File:Desks in an open office space (Unsplash).jpg", 2000),
    "phone":        ("File:Dead battery (Unsplash).jpg", 2000),
    "pebbles":      ("File:Pebble tower (Unsplash).jpg", 2000),
    "cafeteria":    ("File:Shopping mall cafeteria (Unsplash).jpg", 2000),
}
OK_LICENCES = {"CC0", "Public domain", "No restrictions"}

def api(params):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", **params})
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=30))

def fetch(cache, keys=None):
    """Download (or reuse cached) assets. keys limits the set. Raises on any failure so callers can fall back."""
    os.makedirs(cache, exist_ok=True); out = {}
    for key, (title, width) in ASSETS.items():
        if keys is not None and key not in keys: continue
        hit = [f for f in os.listdir(cache) if os.path.splitext(f)[0] == key and os.path.getsize(os.path.join(cache, f)) > 1000]
        if hit: out[key] = os.path.join(cache, hit[0]); continue
        p = {"titles": title, "prop": "imageinfo", "iiprop": "url|extmetadata", "iiextmetadatafilter": "LicenseShortName|Artist"}
        if width: p["iiurlwidth"] = width
        ii = next(iter(api(p)["query"]["pages"].values()))["imageinfo"][0]
        lic = ii["extmetadata"].get("LicenseShortName", {}).get("value", "?")
        if lic not in OK_LICENCES: raise RuntimeError(f"{title}: licence {lic} not in {OK_LICENCES}")
        url = (ii.get("thumburl") or ii["url"]).split("?")[0]
        if width and not ii.get("thumburl"): url = ii["url"].split("?")[0]
        ext = os.path.splitext(url)[1].lower() or ".bin"
        path = os.path.join(cache, key + ext)
        if not os.path.exists(path) or os.path.getsize(path) < 1000:
            try:
                subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "120", "-A", UA, "-o", path, url], check=True); time.sleep(1)
                with open(path, "rb") as fh:
                    if fh.read(1) == b"<" or os.path.getsize(path) < 1000: raise RuntimeError(f"{title}: got an HTML/error page")
            except Exception:
                if os.path.exists(path): os.remove(path)   # our own partial download, so the cache never keeps junk
                raise
        out[key] = path
    return out

if __name__ == "__main__":
    print(json.dumps(fetch(sys.argv[1] if len(sys.argv) > 1 else "out/formats_v3_assets"), indent=1))

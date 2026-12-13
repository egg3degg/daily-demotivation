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
}
OK_LICENCES = {"CC0", "Public domain", "No restrictions"}

def api(params):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", **params})
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=30))

def fetch(cache):
    os.makedirs(cache, exist_ok=True); out = {}
    for key, (title, width) in ASSETS.items():
        p = {"titles": title, "prop": "imageinfo", "iiprop": "url|extmetadata", "iiextmetadatafilter": "LicenseShortName|Artist"}
        if width: p["iiurlwidth"] = width
        ii = next(iter(api(p)["query"]["pages"].values()))["imageinfo"][0]
        lic = ii["extmetadata"].get("LicenseShortName", {}).get("value", "?")
        if lic not in OK_LICENCES: raise SystemExit(f"{title}: licence {lic} not in {OK_LICENCES}")
        url = (ii.get("thumburl") or ii["url"]).split("?")[0]
        ext = os.path.splitext(url)[1].lower() or ".bin"
        path = os.path.join(cache, key + ext)
        if not os.path.exists(path) or os.path.getsize(path) < 1000:
            subprocess.run(["curl", "-sSL", "--retry", "3", "-A", UA, "-o", path, url], check=True); time.sleep(1)
        out[key] = path
    return out

if __name__ == "__main__":
    print(json.dumps(fetch(sys.argv[1] if len(sys.argv) > 1 else "out/formats_v3_assets"), indent=1))

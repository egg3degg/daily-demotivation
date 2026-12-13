"""Contact sheet: key frames / slides of every formats-v3 sample on one PNG."""
import os, subprocess
from PIL import Image, ImageDraw
from common import *

TH = 420   # thumbnail height
ROWS = [  # (label, [(file, time_s or None for images)])
    ("1  video_reel", [("video_reel/video_reel.mp4", t) for t in (0.0, 2.8, 8.6)]),
    ("2  dictionary", [("dictionary/dictionary.mp4", 0.0), ("dictionary/dictionary.mp4", 3.0), ("dictionary/dictionary.mp4", 7.8), ("dictionary/dictionary_1080x1350.png", None)]),
    ("3  corporate_translator", [("corporate_translator/corporate_translator.mp4", t) for t in (0.0, 2.4, 12.8)] + [("corporate_translator/carousel/slide_%d.png" % i, None) for i in (1, 3)]),
    ("4  poster_carousel", [("poster_carousel/slide_%d.png" % i, None) for i in (1, 2, 3, 4)]),
    ("5  conspiracy_voice", [("conspiracy_voice/conspiracy_voice.mp4", t) for t in (0.0, 3.4, 9.3)]),
    ("6a coded_animation: weekend pie", [("coded_animation/coded_animation_weekend_pie.mp4", t) for t in (0.0, 1.2, 3.0, 6.0)]),
    ("6b coded_animation: motivation loading", [("coded_animation/coded_animation_motivation_loading.mp4", t) for t in (0.0, 1.2, 3.4, 5.8, 8.0)]),
    ("7  chat_mockup", [("chat_mockup/chat_mockup.mp4", t) for t in (0.0, 1.0, 3.2, 9.6)]),
]

def grab(path, t):
    if t is None: im = Image.open(path).convert("RGB")
    else:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
        import io; im = Image.open(io.BytesIO(raw)).convert("RGB")
    return im.resize((int(im.width * TH / im.height), TH), Image.LANCZOS)

def build(out=None):
    out = out or out_path("contact_sheet.png"); pad, lab = 24, 300
    rows = []
    for label, items in ROWS:
        ims = [grab(os.path.join(OUT, f), t) for f, t in items if os.path.exists(os.path.join(OUT, f))]
        if ims: rows.append((label, ims))
    W = lab + max(sum(i.width + pad for i in ims) for _, ims in rows) + pad
    H = 110 + len(rows) * (TH + pad) + pad
    sheet = Image.new("RGB", (W, H), INK); d = ImageDraw.Draw(sheet)
    d.text((pad, 30), "Daily Dose of Demotivation \u00b7 formats v3 samples", font=font("serif", 54), fill=BONE)
    y = 110
    for label, ims in rows:
        f = font("sans_sb", 28); yy = y + 10
        for l in wrap(label, f, lab - 2 * pad): d.text((pad, yy), l, font=f, fill=BONE); yy += 38
        x = lab
        for im in ims: sheet.paste(im, (x, y)); x += im.width + pad
        y += TH + pad
    sheet.save(out); return out

if __name__ == "__main__":
    print(build())

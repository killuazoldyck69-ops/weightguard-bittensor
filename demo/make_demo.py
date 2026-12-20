"""Render captioned demo slides -> mp4 (no voice/face)."""
from PIL import Image, ImageDraw, ImageFont
import subprocess, os
W, H = 1920, 1080
BG, FG, ACC, WARN = (10, 14, 24), (235, 240, 250), (80, 220, 180), (255, 190, 80)
def font(sz, bold=False):
    for p in [f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()
SLIDES = [
 ("WeightGuard for Bittensor", "Pre-flight checks for validator weight vectors.\nCatch a bad set_weights before it costs a tempo of emissions.", 6),
 ("The problem", "One duplicated UID, one NaN, one miner taking 42%\nof rewards — on-chain, public, and paid out.\nRaw float arrays hide concentration and churn.", 7),
 ("weightguard check", "$ python3 -m weightguard check weights.json --prev prev.json\n\nVerdict: WARN\nTop UID 0 share 42.00%   top-5 90.00%\nHHI 0.2446   effective miners 4.1   gini 0.403\nChurn vs previous: turnover 27.95%\n[WARN] concentration: UID 0 takes 42.0% (cap 20%)", 10),
 ("weightguard fix", "$ python3 -m weightguard fix weights.json --cap 0.20\n\nCaps any UID's share, redistributes excess pro-rata\n(water-filling), outputs set_weights-ready JSON:\nuids [0..7]  weights [0.20, 0.20, 0.18, 0.15, ...]", 8),
 ("simulate + CI gate", "$ weightguard simulate weights.json --pool 10\nUID 0   42.00%   4.200000 TAO\n\n$ weightguard check weights.json --strict   # exit 1\nDrop it in CI: bad weights never merge.", 8),
 ("Zero dependencies", "Python stdlib only. JSON / CSV / stdin in,\ntext / JSON / Markdown reports out.\nLibrary API for validator loops:\nanalyze(zip(uids, weights), prev=last) -> verdict", 8),
 ("WeightGuard", "github.com/killuazoldyck69-ops/weightguard-bittensor\nTrack 2: Developer Tools & Infrastructure\n2026 Bittensor Global Hackathon", 6),
]
os.makedirs("demo/slides", exist_ok=True)
for i, (title, body, _) in enumerate(SLIDES):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 24, H], fill=ACC)
    d.text((120, 130), title, font=font(84, True), fill=ACC if i else FG)
    d.multiline_text((120, 300), body, font=font(52), fill=FG, spacing=22)
    img.save(f"demo/slides/{i}.png")
    if i == 0: img.save("demo/thumbnail.png")
with open("demo/list.txt", "w") as f:
    for i, (_, _, dur) in enumerate(SLIDES):
        f.write(f"file 'slides/{i}.png'\nduration {dur}\n")
    f.write(f"file 'slides/{len(SLIDES)-1}.png'\n")
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "demo/list.txt",
                "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "demo/weightguard-demo.mp4"],
               check=True, capture_output=True)
print("done", sum(d for _, _, d in SLIDES), "s")

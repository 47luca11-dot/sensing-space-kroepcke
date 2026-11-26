# Lädt kleine Vorschaubilder (330 px) aller plausiblen Kandidaten und baut Kontaktbögen zum Sichten.
# Aufruf: python -I thumbs.py <thumbdir>
import json, os, sys, time, re, urllib.request
from PIL import Image, ImageDraw
ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
K = json.load(open(os.path.join(ROOT, "data", "photogrammetrie", "ernst_august", "kandidaten.json"), encoding="utf-8"))
TD = sys.argv[1]; os.makedirs(TD, exist_ok=True)
UA = "hannover-game-photogrammetry/1.0"
idx = []
for i, f in enumerate(K["files"]):
    if "jpeg" not in (f.get("mime") or "") or not f.get("thumb"): continue
    m = re.search(r"(1[5-9]\d\d|20\d\d)", f.get("date") or "")
    if m and int(m.group(1)) < 1960: continue
    idx.append(i)
print(len(idx), "Vorschauen")
for i in idx:
    p = os.path.join(TD, f"{i:04d}.jpg")
    if os.path.exists(p): continue
    u = re.sub(r"/\d+px-", "/330px-", K["files"][i]["thumb"])
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60) as r: open(p, "wb").write(r.read())
            break
        except Exception as e: print(i, e); time.sleep(10 * (k + 1))
    time.sleep(0.4)
# Kontaktbögen 6x5
ok = [i for i in idx if os.path.exists(os.path.join(TD, f"{i:04d}.jpg"))]
for s in range(0, len(ok), 30):
    sheet = Image.new("RGB", (6 * 330, 5 * 300), "white"); d = ImageDraw.Draw(sheet)
    for j, i in enumerate(ok[s:s + 30]):
        im = Image.open(os.path.join(TD, f"{i:04d}.jpg")).convert("RGB"); im.thumbnail((326, 276))
        x, y = (j % 6) * 330, (j // 6) * 300; sheet.paste(im, (x + 2, y + 22)); d.text((x + 4, y + 4), str(i), fill="red")
    sheet.save(os.path.join(TD, f"sheet_{s // 30:02d}.jpg"), quality=85)
print("fertig", len(ok))

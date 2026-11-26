# Kontaktbögen aus einem Bildordner (zum Sichten). Aufruf: python -I sheets.py <bildordner> <ausgabeordner>
import os, sys, glob
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
fs = sorted(glob.glob(os.path.join(src, "*.jpg")))
for s in range(0, len(fs), 20):
    sheet = Image.new("RGB", (5 * 400, 4 * 380), "white"); d = ImageDraw.Draw(sheet)
    for j, f in enumerate(fs[s:s + 20]):
        try: im = Image.open(f).convert("RGB")
        except Exception: continue
        im.thumbnail((396, 350)); x, y = (j % 5) * 400, (j // 5) * 380
        sheet.paste(im, (x + 2, y + 26)); d.text((x + 4, y + 4), os.path.basename(f), fill="red")
    sheet.save(os.path.join(out, f"sheet_{s // 20:02d}.jpg"), quality=80)
print(len(fs))

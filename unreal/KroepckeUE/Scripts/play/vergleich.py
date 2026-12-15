# vergleich.py <browser.png> <ue.png> <out.jpg> [crop_ue=x0,y0,x1,y1] : übereinander (hochkant fürs Handy), Beschriftung
import sys
from PIL import Image, ImageDraw, ImageFont
b = Image.open(sys.argv[1]).convert("RGB"); u = Image.open(sys.argv[2]).convert("RGB")
if len(sys.argv) > 4 and sys.argv[4]:
    u = u.crop(tuple(int(v) for v in sys.argv[4].split(",")))
W = 1100
def fit(im): return im.resize((W, round(im.size[1] * W / im.size[0])), Image.LANCZOS)
b, u = fit(b), fit(u)
try: f = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 30)
except Exception: f = ImageFont.load_default()
out = Image.new("RGB", (W, b.size[1] + u.size[1] + 120), (16, 18, 22))
d = ImageDraw.Draw(out)
d.text((14, 10), "BROWSER", fill=(159, 224, 255), font=f); out.paste(b, (0, 54))
y = 54 + b.size[1] + 12
d.text((14, y), "UNREAL (PIE)", fill=(255, 198, 90), font=f); out.paste(u, (0, y + 44))
out.save(sys.argv[3], quality=88); print(sys.argv[3], out.size)

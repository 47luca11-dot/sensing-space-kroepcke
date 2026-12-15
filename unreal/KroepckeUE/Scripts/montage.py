# montage.py <figur> <tagA> <tagB> <out> [ansichten]  -> Spalten A|B, Zeilen = Ansichten
import sys
from PIL import Image, ImageDraw
F, A, B, OUT = sys.argv[1:5]; V = (sys.argv[5] if len(sys.argv) > 5 else "vorn,hinten,seite,kopf").split(",")
D = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\Kroepcke_Shots"
w, h = 540, 960
m = Image.new("RGB", (w * 2, h * len(V)), (0, 0, 0)); d = ImageDraw.Draw(m)
for j, v in enumerate(V):
    for i, t in enumerate((A, B)):
        try: im = Image.open(r"%s\%s_%s_Kamera_FP_%s.png" % (D, t, F, v)).convert("RGB").resize((w, h), Image.LANCZOS)
        except Exception: continue
        m.paste(im, (i * w, j * h))
for i, t in enumerate((A, B)): d.text((i * w + 12, 10), "%s – %s" % (F, {"vor": "vorher (2K)", "nach": "nachher (8K)"}.get(t, t)), fill=(255, 255, 255))
m.save(OUT, quality=88); print(OUT)

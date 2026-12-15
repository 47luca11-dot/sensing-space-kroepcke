# Kontaktbogen: python blatt.py ordner ziel.jpg spalten breite [von bis schritt]
import sys, glob
from PIL import Image
o, z, sp, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); F = sorted(glob.glob(o + "/f*.png"))
if len(sys.argv) > 5: F = F[int(sys.argv[5]):int(sys.argv[6]):int(sys.argv[7])]
I = [Image.open(f).convert("RGB") for f in F]; h = int(I[0].height * b / I[0].width); B = Image.new("RGB", (sp * b, -(-len(I) // sp) * h))
for i, m in enumerate(I): B.paste(m.resize((b, h), Image.LANCZOS), (i % sp * b, i // sp * h))
B.save(z, quality=88); print(len(I), B.size)

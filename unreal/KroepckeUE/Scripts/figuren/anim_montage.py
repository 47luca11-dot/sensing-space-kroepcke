# Übersicht anim_<Name>.jpg: Hände (Idle/Walk/Run, links/rechts) vorher|nachher und Gesicht Blinzeln 0/0,5/1, gestapelt (hochkant)
import sys, os
from PIL import Image, ImageDraw
SHOT, N = sys.argv[1], sys.argv[2]
def lade(n, w=300):
    p = os.path.join(SHOT, n)
    if not os.path.exists(p): return Image.new('RGB', (w, int(w * 1.5)), (40, 40, 40))
    im = Image.open(p).convert('RGB'); return im.resize((w, int(w * im.height / im.width)), Image.LANCZOS)
zeilen = []
for clip in ("Idle_Breathing", "Walk", "Run"):
    z = [lade("%s_haende_%s_%s_%s.png" % (N, clip, S, m)) for S in "LR" for m in ("vorher", "nachher")]
    zeilen.append((clip + ": L vorher | L nachher | R vorher | R nachher", z))
zeilen.append(("Gesicht Blinzeln 0 | 0,5 | 1 | Kopf 0 | Kopf 1", [lade("%s_gesicht_nah_%03d_nachher.png" % (N, w), 240) for w in (0, 50, 100)] + [lade("%s_gesicht_kopf_%03d_nachher.png" % (N, w), 240) for w in (0, 100)]))
H = sum(z[1][0].height + 30 for z in zeilen); W = 1200
out = Image.new('RGB', (W, H), (20, 20, 20)); d = ImageDraw.Draw(out); y = 0
for titel, bilder in zeilen:
    d.text((8, y + 8), "%s – %s" % (N, titel), fill=(255, 255, 255)); y += 30
    for k, b in enumerate(bilder): out.paste(b, (k * b.width, y))
    y += bilder[0].height
out.save(os.path.join(SHOT, "anim_%s.jpg" % N), quality=88); print("Übersicht", os.path.join(SHOT, "anim_%s.jpg" % N))

# Sprites zuschneiden (Alpha-Rahmen), Layout anpassen, Kontaktbogen bauen
import json, os, sys
from PIL import Image
D = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\ui\sprites"
L = json.load(open(os.path.join(D, "layout.json"), encoding="utf-8"))
for n, s in L["sprites"].items():
    p = os.path.join(D, n + ".png"); im = Image.open(p).convert("RGBA")
    if s.get("trim_done") and im.size == (s["pw"], s["ph"]): continue
    bb = im.getchannel("A").point(lambda a: 255 if a > 1 else 0).getbbox()
    r = s["res"]
    if bb is None: bb = (0, 0, 1, 1)
    if n in ("st_grade", "ka_kopfbg"): bb = (0, 0) + im.size          # Verläufe: ganze Fläche
    im = im.crop(bb); im.save(p)
    s["x"] += bb[0] / r; s["y"] += bb[1] / r; s["w"] = im.size[0] / r; s["h"] = im.size[1] / r
    s["pw"], s["ph"] = im.size; s["trim_done"] = True
json.dump(L, open(os.path.join(D, "layout.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# Kontaktbogen
if len(sys.argv) > 1:
    namen = [n for n in L["sprites"] if n.startswith(tuple(sys.argv[1].split(",")))]
    ims = [(n, Image.open(os.path.join(D, n + ".png"))) for n in namen]
    W = 1600; x = y = 0; zh = 0; pos = []
    for n, im in ims:
        im.thumbnail((700, 400))
        if x + im.size[0] > W: x = 0; y += zh + 8; zh = 0
        pos.append((x, y, im)); x += im.size[0] + 8; zh = max(zh, im.size[1])
    bog = Image.new("RGB", (W, y + zh + 4), (90, 100, 110))
    for x, y, im in pos: bog.paste(im, (x, y), im)
    bog.save(sys.argv[2]); print("Bogen", sys.argv[2], len(ims))
print("ok", len(L["sprites"]))

# Schieberegler: Daumen aus pz_rng_mid ausschneiden (Unterschied zu min/max), als eigenes Sprite pz_thumb
try:
    import numpy as np
    S = L["sprites"]
    if all(k in S for k in ("pz_rng_min", "pz_rng_max", "pz_rng_mid")):
        md = np.asarray(Image.open(os.path.join(D, "pz_rng_mid.png")).convert("RGBA")).astype(int)
        h, w = md.shape[:2]
        oben = md[:3, :, 3].max(0) > 40                   # nur der Daumen reicht bis an den oberen Rand (Spur ist schmaler)
        xs = np.nonzero(oben)[0]
        c = (xs.min() + xs.max() + 1) / 2.0; bb = (int(round(c - h / 2)), 0, int(round(c + h / 2)), h)
        th = Image.open(os.path.join(D, "pz_rng_mid.png")).convert("RGBA").crop(bb); th.save(os.path.join(D, "pz_thumb.png"))
        s = S["pz_rng_mid"]; r = s["res"]
        S["pz_thumb"] = dict(x=s["x"] + bb[0] / r, y=s["y"] + bb[1] / r, w=th.size[0] / r, h=th.size[1] / r, res=r, el=s["el"], anchor=s["anchor"],
                             vw=s["vw"], vh=s["vh"], pw=th.size[0], ph=th.size[1], trim_done=True)
        json.dump(L, open(os.path.join(D, "layout.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("Daumen", bb, th.size)
except Exception as e:
    print("Daumen-Fehler", e)

# Taube: Gefieder-Texturen malen (2K-Atlas) aus raster.npz -> T_Taube_<variante>.png, T_Taube_Normal.png, T_Taube_Maske.png
# uv run --no-project --python 3.11 --with numpy,scipy,pillow python d_textur.py <Import/Tauben>
import sys, os, json, math, numpy as np
from scipy import ndimage
from PIL import Image

D = sys.argv[1]; N = 2048
z = np.load(os.path.join(D, "raster.npz")); um = json.load(open(os.path.join(D, "koerper_umfang.json")))
tv, tuv, co, nr = z["tri_v"], z["tri_uv"], z["co"], z["nr"]
ATT = {k: z[k] for k in ("teil", "fa", "ft", "fi")}
# ---------- Rastern ----------
buf = {k: np.zeros((N, N), np.float32) for k in ("px", "py", "pz", "nx", "ny", "nz", "teil", "fa", "ft", "fi")}
ok = np.zeros((N, N), bool)
for t in range(len(tv)):
    P = tuv[t] * N; P[:, 1] = N - P[:, 1]
    x0, y0 = np.floor(P.min(0)).astype(int); x1, y1 = np.ceil(P.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, N - 1), min(y1, N - 1)
    if x1 < x0 or y1 < y0: continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    (ax, ay), (bx, by), (cx, cy) = P
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-9: continue
    l0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
    l1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
    l2 = 1 - l0 - l1
    m = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
    if not m.any(): continue
    yy, xx = gy[m].astype(int), gx[m].astype(int)
    L = np.stack([l0[m], l1[m], l2[m]], 1)
    vi = tv[t]
    for k, arr in (("p", co), ("n", nr)):
        val = L @ arr[vi]
        for j, c in enumerate("xyz"): buf[k + c][yy, xx] = val[:, j]
    for k in ("teil", "fa", "ft", "fi"):
        a = ATT[k][vi]
        buf[k][yy, xx] = (L @ a) if k != "teil" else a[0]
    ok[yy, xx] = True
# Ränder auffüllen (nächstes gültiges Pixel)
_, (iy, ix) = ndimage.distance_transform_edt(~ok, return_indices=True)
for k in buf: buf[k] = buf[k][iy, ix]
print("gerastert, belegt %.1f %%" % (100 * ok.mean()))
X, Y, Zp = buf["px"], buf["py"], buf["pz"]; TEIL = np.rint(buf["teil"]).astype(int); FA, FT, FI = buf["fa"], buf["ft"], buf["fi"]
U = (np.arange(N) + 0.5)[None, :] / N * np.ones((N, 1)); Vv = 1 - (np.arange(N) + 0.5)[:, None] / N * np.ones((1, N))


def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


rng = np.random.default_rng(7)
GR = rng.random((64, 64, 64)).astype(np.float32)


def rausch(x, y, z_, f, okt=4):
    s = 0; a = 1; tot = 0
    for o in range(okt):
        c = np.stack([(x * f * 2 ** o) % 64, (y * f * 2 ** o) % 64, (z_ * f * 2 ** o) % 64])
        s = s + a * ndimage.map_coordinates(GR, c.reshape(3, -1), order=1, mode="wrap").reshape(x.shape); tot += a; a *= 0.5
    return s / tot


n1 = rausch(X, Y, Zp, 90); n2 = rausch(X, Y, Zp, 400, 3); n3 = rausch(X, Y, Zp, 30, 3)
# ---------- Körper-Koordinaten ----------
LIN = np.array(um["LIN"]); sl = np.linalg.norm(np.diff(LIN, axis=0), axis=1); LG = sl.sum()
korp = TEIL == 0
S = np.clip((Vv - 0.003) / 0.994, 0, 1); PHI = ((U - 0.002) / (0.5 * (1 - 0.008)) - 0.5) * 2 * np.pi
umf = np.interp(S, (np.arange(64) + 0.5) / 64, um["umfang"])
AA = PHI / (2 * np.pi) * umf; BB = -S * LG                      # metrisch, BB wächst zum Schwanz
H = np.zeros((N, N), np.float32)                                  # Höhenfeld für Normalen
# Körperfedern: Schuppenmuster, kleiner am Kopf
sp = np.clip(umf / 0.30, 0.45, 1.0) * 0.0052
jit = (n2 - 0.5) * 0.9 + (n1 - 0.5) * 0.6
r_ = np.floor(BB / sp + jit * 0.35); yy = BB / sp + jit * 0.35 - r_; xx = (AA / (sp * (1.0 + 0.3 * n1)) + 0.5 * (r_ % 2) + jit * 0.4) % 1 - 0.5
rand = 0.62 + 0.38 * np.sqrt(np.clip(1 - (2 * xx) ** 2, 0, 1))
schuppe = np.where(yy < rand, yy / rand, 0.0)
H += korp * (schuppe ** 1.5 * 0.6 + n2 * 0.25)
kante = korp * sm(yy, rand - 0.12, rand - 0.02) * (yy < rand)

# ---------- Federkarten ----------
fed = (TEIL >= 1) & (TEIL <= 3)
kiel_breite = np.where(TEIL == 1, 0.035, 0.03)
aussen = np.where(TEIL == 1, np.where(FI > 0.6, 0.30, 0.42), np.where(TEIL == 3, np.where(FI > 0.42, 0.35, 0.5), 0.45))
dk = np.abs(FA - aussen)
kiel = (1 - sm(dk, 0.0, kiel_breite)) * (FT < 0.97)
aeste = 0.5 + 0.5 * np.sin((dk * 55 + FT * 18) * 2 * np.pi * 3.0)
H += fed * (kiel * 1.2 + aeste * 0.18 * (1 - kiel))
# ---------- Decken-Raster (angelegter Flügel + Flughaut oben) ----------
zu = TEIL == 6; memo = TEIL == 4; memu = TEIL == 5
# Deckfedern als Schuppen in (ft,fa)
cA = np.where(zu, FA * 9.0, FT * 7.0); cB = np.where(zu, FT * 15.0, FA * 18.0)
cB = cB + (n2 - 0.5) * 0.7 + (n3 - 0.5) * 0.8; cA = cA + (n1 - 0.5) * 0.9
rr = np.floor(cB); ty = cB - rr; tx = (cA + 0.5 * (rr % 2)) % 1 - 0.5
rdk = 0.6 + 0.4 * np.sqrt(np.clip(1 - (2 * tx) ** 2, 0, 1))
deckschuppe = np.where(ty < rdk, ty / rdk, 0)
# gestapelte Handschwingen auf dem angelegten Flügel
hs_zu = zu * sm(FT, 0.62, 0.70)
stapel = ((FA * 7 + FT * 1.5) % 1)
H += zu * ((1 - hs_zu) * deckschuppe ** 1.5 * 0.55 + hs_zu * sm(stapel, 0.82, 0.95) * 0.7) + memo * deckschuppe ** 1.5 * 0.45
# Beine: Schilder
bein = TEIL == 7
H += bein * (0.5 + 0.5 * np.sin(FT * 2 * np.pi * 16)) ** 0.5 * 0.6 + bein * (0.5 + 0.5 * np.sin(FA * 2 * np.pi * 5)) * 0.2
H += (TEIL == 9) * n2 * 1.2

PAL = {
    "blau": dict(kopf="5f6672", hals="4a5058", brust="68707c", bauch="788090", mantel="9ea6b2", buerzel="a9b0ba", decken="a8afba",
                 karo="a8afba", karo_m=0.0, binde="1f2023", hs="4b4f56", hs_spitze="2a2c30", as_="838b97", as_spitze="3d4046",
                 schwanz="737a85", band="202124", unterfl="d9dce0", schillern=1.0, weiss=0.0),
    "dunkel": dict(kopf="3c4047", hals="333a3c", brust="40444b", bauch="474b53", mantel="4d5159", buerzel="50545c", decken="5c616a",
                   karo="26282c", karo_m=0.85, binde="1d1e20", hs="2d2f34", hs_spitze="1d1e21", as_="44484f", as_spitze="25272b",
                   schwanz="3f434a", band="17181a", unterfl="8a8e95", schillern=1.0, weiss=0.0),
    "hell": dict(kopf="959ba4", hals="868d8e", brust="aeb3ba", bauch="bdc1c7", mantel="cdd0d5", buerzel="d4d7db", decken="d3d6db",
                 karo="b9bcc2", karo_m=0.25, binde="85878c", hs="9ca1a8", hs_spitze="6b6f75", as_="b6bac0", as_spitze="7d8187",
                 schwanz="b1b6bd", band="676b71", unterfl="e8e9eb", schillern=0.55, weiss=0.0),
    "rot": dict(kopf="6b4e45", hals="58453f", brust="76564a", bauch="846356", mantel="8f6c5d", buerzel="967565", decken="9b7765",
                karo="5b3b31", karo_m=0.7, binde="4a2e26", hs="6b524a", hs_spitze="47352f", as_="86685a", as_spitze="4f3a32",
                schwanz="7c5f53", band="3e2a24", unterfl="c6b6ad", schillern=0.8, weiss=0.0),
    "scheck": dict(kopf="5f6672", hals="4a5058", brust="68707c", bauch="788090", mantel="9ea6b2", buerzel="a9b0ba", decken="a8afba",
                   karo="6f7782", karo_m=0.45, binde="1f2023", hs="4b4f56", hs_spitze="2a2c30", as_="838b97", as_spitze="3d4046",
                   schwanz="737a85", band="202124", unterfl="d9dce0", schillern=0.9, weiss=1.0),
}


def hx(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def mix(a, b, t):
    t = np.asarray(t, np.float32)[..., None] if np.ndim(t) else t
    return a * (1 - t) + b * t


def farbe(p):
    c = {k: lin(hx(v)) for k, v in p.items() if isinstance(v, str)}
    img = np.zeros((N, N, 3), np.float32)
    # Körper
    dors = np.abs(PHI) < np.pi * 0.5 + 0.35 * (n1 - 0.5)
    kopf = sm(S, 0.84, 0.88)
    hals_unten = np.where(dors, 0.655, 0.585) + 0.03 * (n1 - 0.5)
    hals = sm(S, hals_unten - 0.015, hals_unten + 0.015) * (1 - kopf)
    rumpf = mix(np.broadcast_to(c["bauch"], (N, N, 3)), c["brust"], sm(S, 0.40, 0.55))
    ruecken = mix(np.broadcast_to(c["buerzel"], (N, N, 3)), c["mantel"], sm(S, 0.30, 0.38))
    ruecken = mix(np.broadcast_to(c["schwanz"], (N, N, 3)), ruecken, sm(S, 0.09, 0.15))
    seite = sm(np.abs(PHI), np.pi * 0.42, np.pi * 0.62)
    k = mix(ruecken, rumpf, seite)
    k = mix(k, c["hals"], hals)
    k = mix(k, c["kopf"], kopf)
    k = k * (0.94 + 0.10 * n1[..., None]) * (1 - 0.04 * kante[..., None])
    img = np.where(korp[..., None], k, img)
    # angelegter Flügel
    sch = mix(np.broadcast_to(c["mantel"], (N, N, 3)), c["decken"], sm(FT, 0.08, 0.16))
    karo = (ty > 0.12) & (ty < rdk * 0.8) & (np.abs(tx) < 0.36 * (1 - ty))
    sch = mix(sch, c["karo"], karo * p["karo_m"] * sm(FT, 0.12, 0.2) * (1 - sm(FT, 0.56, 0.6)))
    sch = sch * (1 - 0.05 * (deckschuppe > 0.85)[..., None] * (FT < 0.6)[..., None])
    sch = mix(sch, c["mantel"] * 0.92, sm(FT, 0.56, 0.60) * (1 - hs_zu))
    rw = 0.025 * (n3 - 0.5)
    b1 = sm(FT, 0.455 + 0.06 * FA + rw, 0.47 + 0.06 * FA + rw) * (1 - sm(FT, 0.51 + 0.06 * FA + rw, 0.525 + 0.06 * FA + rw))
    b2 = sm(FT, 0.585 + 0.05 * FA + rw, 0.60 + 0.05 * FA + rw) * (1 - sm(FT, 0.64 + 0.05 * FA + rw, 0.655 + 0.05 * FA + rw))
    sch = mix(sch, c["binde"], (b1 + b2) * (1 - sm(FA, 0.80, 0.92)))
    hsf = mix(np.broadcast_to(c["hs"], (N, N, 3)), c["hs_spitze"], sm(FT, 0.80, 0.97))
    hsf = hsf * (1 + 0.12 * sm(stapel, 0.85, 0.95)[..., None])
    sch = mix(sch, hsf, hs_zu)
    img = np.where(zu[..., None], sch * (0.95 + 0.08 * n1[..., None]), img)
    # Flughaut oben (FA = Spannweite, FT = Profiltiefe)
    mo = mix(np.broadcast_to(c["decken"], (N, N, 3)), c["mantel"], (1 - sm(FT, 0.02, 0.12)))
    karo2 = (ty > 0.12) & (ty < rdk * 0.8) & (np.abs(tx) < 0.36 * (1 - ty))
    mo = mix(mo, c["karo"], karo2 * p["karo_m"] * (1 - sm(FA, 0.55, 0.65)))
    mo = mix(mo, (c["hs"] + c["decken"]) * 0.5, sm(FA, 0.58, 0.68))            # Handdecken dunkler
    bb = (sm(FT, 0.60, 0.64) * (1 - sm(FT, 0.74, 0.78)) + sm(FT, 0.88, 0.92)) * (1 - sm(FA, 0.5, 0.58))
    mo = mix(mo, c["binde"], bb * (0.8 + 0.2 * n3))
    img = np.where(memo[..., None], mo * (0.74 - 0.12 * sm(FA, 0.35, 0.65)[..., None]) * (0.93 + 0.1 * n1[..., None]) * (1 - 0.11 * sm(deckschuppe, 0.7, 0.95)[..., None]), img)
    img = np.where(memu[..., None], mix(np.broadcast_to(c["unterfl"], (N, N, 3)), c["mantel"], (1 - sm(FT, 0.0, 0.25)) * 0.5) * (0.95 + 0.08 * n1[..., None]), img)
    # Schwingen
    inner = FA > aussen
    hs = mix(np.broadcast_to(c["hs"], (N, N, 3)), c["mantel"] * 0.8, (1 - FI) * 0.5 * inner)
    hs = mix(hs, c["hs_spitze"], sm(FT, 0.55, 0.85) * (0.5 + 0.5 * FI))
    hs = mix(hs, c["hs_spitze"] * 0.8, kiel * 0.6)
    img = np.where((TEIL == 1)[..., None], hs * (1 - 0.06 * aeste[..., None]), img)
    asw = mix(np.broadcast_to(c["as_"], (N, N, 3)), c["binde"], sm(FT, 0.50, 0.53) * (1 - sm(FT, 0.60, 0.63)) * (FI < 0.8))
    asw = mix(asw, c["as_spitze"], sm(FT, 0.84, 0.93))
    img = np.where((TEIL == 2)[..., None], asw * (1 - 0.05 * aeste[..., None]), img)
    sw = mix(np.broadcast_to(c["schwanz"], (N, N, 3)), c["band"], sm(FT, 0.76, 0.80) * (1 - sm(FT, 0.92, 0.95)))
    sw = mix(sw, np.array([0.80, 0.81, 0.82]) ** 2.2, (FI > 0.42) * (FA < 0.33) * (FT < 0.75) * (p["karo_m"] < 0.8))   # weiße Außenfahne
    img = np.where((TEIL == 3)[..., None], sw * (1 - 0.05 * aeste[..., None]), img)
    # Beine, Schnabel, Wachshaut, Auge
    bf = lin(hx("b8524c")) * (0.85 + 0.15 * (0.5 + 0.5 * np.sin(FT * 2 * np.pi * 16)))[..., None]
    zehe = bein & (U > K_BEIN_U0 + 0.5 * 0.25)
    bf = np.where((zehe & (FT > 0.84))[..., None], lin(hx("2b2523")), bf)
    img = np.where(bein[..., None], bf, img)
    img = np.where((TEIL == 8)[..., None], mix(lin(hx("2c2a2a")), lin(hx("4a4542")), sm(FT, 0.75, 1.0)) * (0.9 + 0.2 * n2[..., None]), img)
    img = np.where((TEIL == 9)[..., None], lin(hx("dcd8ce")) * (0.85 + 0.25 * n2[..., None]), img)
    au = TEIL == 10
    auge = np.where((FT < 0.20)[..., None], lin(hx("0b0b0b")),
                    np.where((FT < 0.50)[..., None], mix(lin(hx("e0761f")), lin(hx("c2402a")), sm(FT, 0.25, 0.48)) * (0.8 + 0.4 * (0.5 + 0.5 * np.sin(FA * 2 * np.pi * 40)))[..., None],
                             mix(lin(hx("6d5550")), lin(hx("8f8e94")), sm(FT, 0.5, 0.62))))
    img = np.where(au[..., None], auge, img)
    # gescheckt: weiße Flecken
    if p["weiss"] > 0:
        w = (rausch(X, Y, Zp, 22, 3) > 0.56) | ((TEIL == 1) & (np.isin(np.rint(FI * 9), [6, 8, 9])))
        w &= (TEIL <= 6)
        img = np.where(w[..., None], lin(hx("e9e8e4")) * (0.93 + 0.07 * n1[..., None]), img)
    return img


K_BEIN_U0 = 0.5
mask = np.zeros((N, N, 3), np.float32)
dors_ = np.abs(PHI) < np.pi * 0.5
hals_m = korp * sm(S, np.where(dors_, 0.655, 0.585) - 0.01, np.where(dors_, 0.655, 0.585) + 0.02) * (1 - sm(S, 0.83, 0.87))
mask[..., 0] = hals_m * (0.7 + 0.3 * n2)
mask[..., 1] = np.select([TEIL == 10, TEIL == 8, TEIL == 7, TEIL == 9], [0.06, 0.38, 0.5, 0.8], 0.66) - 0.14 * hals_m
mask[..., 2] = (TEIL == 10) * 1.0
Image.fromarray((np.clip(mask, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(D, "T_Taube_Maske.png"))
# Normalen (OpenGL-Konvention, Y = +v)
Hs = ndimage.gaussian_filter(H, 0.7)
gy, gx = np.gradient(Hs)
st = np.where(korp, 0.9, np.where(fed, 1.0, 0.9))
nx_, ny_ = -gx * st, gy * st
nz_ = np.ones_like(nx_); ln = np.sqrt(nx_ ** 2 + ny_ ** 2 + 1)
nimg = np.stack([nx_ / ln, ny_ / ln, nz_ / ln], -1) * 0.5 + 0.5
Image.fromarray((nimg * 255 + 0.5).astype(np.uint8)).save(os.path.join(D, "T_Taube_Normal.png"))
# Alpha: ausgefranste Fahnen der Schwung-/Schwanzfedern, Kerben, gezackte Unterkante des angelegten Flügels
fr = rausch(X * 1.0, Y * 1.0, Zp * 1.0, 900, 2)
kerbe = (np.sin(FT * 2 * np.pi * 23 + FI * 7) > 0.93) & (rausch(X, Y, Zp, 300, 1) > 0.55)
abst = np.where(FA < aussen, FA / np.maximum(aussen, 1e-3), (1 - FA) / np.maximum(1 - aussen, 1e-3))   # 0 am Rand, 1 am Kiel
saum = 0.05 + 0.10 * fr + 0.05 * (FT > 0.85)
ALPHA = np.ones((N, N), np.float32)
ALPHA = np.where(fed, sm(abst, saum, saum + 0.04) * (1 - (kerbe & (abst < 0.45)) * 1.0), ALPHA)
ALPHA = np.where(fed & (FT > 0.985), 0.0, ALPHA)
zacke = np.abs(((FT * 16 + 0.5 * FI) % 1) - 0.5) * 2               # Federspitzen an der Unterkante
ALPHA = np.where(zu & (FA > 0.90 + 0.07 * zacke) & (FT > 0.35), 0.0, ALPHA)
ALPHA = np.where(zu & (FT > 0.93) & (np.abs(((FA * 7) % 1) - 0.5) * 2 > 0.7 + 0.3 * (1 - (FT - 0.93) / 0.07)), 0.0, ALPHA)
ALPHA = ALPHA.astype(np.float32)
for name, p in PAL.items():
    img = farbe(p)
    rgba = np.dstack([srgb(img), ALPHA])
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(D, "T_Taube_%s.png" % name))
    print("Textur", name)

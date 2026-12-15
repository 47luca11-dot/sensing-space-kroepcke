# Hörprobe vorher/nachher -> Saved/Sound/hoerprobe_vorher_nachher.mp3 + Kapitelliste .txt. Offline gemischt aus fertig/ mit den Pegeln aus spiel/sound.py
# (ohne Unreal-Hall und -Dämpfung). Ein tiefer Ton = vorher, zwei hohe Töne = nachher.
import ast, subprocess
from klang import *
from scipy.ndimage import minimum_filter1d
AUS = os.path.join(HIER, "..", "..", "Saved", "Sound"); ALT = os.path.join(HIER, "..", "..", "Import", "Tauben", "sound_alt_0312")
if not os.path.isdir(ALT): ALT = os.path.join(HIER, "..", "..", "Import", "Tauben", "sound")
src = open(os.path.join(HIER, "..", "spiel", "sound.py"), encoding="utf-8").read()
L = next(eval(compile(ast.Expression(k.value), "", "eval"), {"dict": dict}) for k in ast.parse(src).body if isinstance(k, ast.Assign) and k.targets[0].id == "L")


def lade(p, stereo=True):
    sr, x = wavfile.read(p); x = x.astype(float) / 32768
    if sr != SR: x = signal.resample_poly(x, SR, sr, axis=0)
    return np.stack([x, x], 1) if x.ndim == 1 else x


def f(n): return lade(os.path.join(HIER, "fertig", n + ".wav"))
def loop(n, d, g=0.0, p=0):
    x = np.roll(f(n), -p, axis=0); m = int(d * SR); return np.tile(x, (m // len(x) + 1, 1))[:m] * db(g)
def leer(d): return np.zeros((int(d * SR), 2))
def setz(y, x, t, g=0.0, pan=0.0):
    i = int(t * SR); x = x[:max(0, len(y) - i)]; y[i:i + len(x)] += x * db(g) * np.array([min(1, 1 - pan), min(1, 1 + pan)])
def rampe(x, a=.4, b=.4):
    x = x.copy(); n, m = int(a * SR), int(b * SR); x[:n] *= np.linspace(0, 1, n)[:, None]; x[-m:] *= np.linspace(1, 0, m)[:, None]; return x
def linie(pkt, d): return np.interp(np.arange(int(d * SR)) / SR, *zip(*pkt))[:, None]


# ---- vorher: fx.js des Browserspiels nachgebaut ----
def alt_schritt(v):
    m = int(.35 * SR); t = np.arange(m) / SR; x = rng.uniform(-1, 1, m); b, a = signal.butter(2, (700 + v * 260) / (SR / 2)); x = signal.lfilter(b, a, x)
    h = np.where(t < .008, t / .008, np.exp(-(t - .008) * 5.0 / (.13 + v * .01))); return np.stack([x * h * .25] * 2, 1)
def alt_wind(d):
    x = np.tile(rng.uniform(-1, 1, SR // 2), int(d * 2) + 2)[:int(d * SR)]; b, a = signal.butter(2, 380 / (SR / 2)); return np.stack([signal.lfilter(b, a, x) * .05] * 2, 1)


def gang(y, boden, art, t0, t1, takt, g=0.0, nass=False):
    t = t0; i = 0; n = 6 if art == "schleichen" else 8; alt = 0
    while t < t1:
        k = int(rng.integers(1, n + 1)); k = k % n + 1 if k == alt else k; alt = k; pan = .12 if i % 2 else -.12
        setz(y, f("schritt_%s_%s_%d" % (boden, art, k)), t, g + rng.uniform(-1.5, 1.5), pan)
        if nass: setz(y, f("schritt_nass_%s_%d" % (art, rng.integers(1, 7))), t, g - 6, pan)
        setz(y, f("stoff_%s_%d" % ("rennen" if art == "rennen" else "gehen", rng.integers(1, 9))), t + .05, g - 16, -pan); t += takt * rng.uniform(.96, 1.04); i += 1


teile = []; kap = []
def dazu(titel, x): kap.append((sum(len(a) for a in teile) / SR, titel)); teile.append(x); teile.append(leer(.5))
def ton(neu):
    y = leer(.6); t = np.arange(int(.12 * SR)) / SR
    for q in ((0, .17) if neu else (0,)):
        z = np.sin(2 * np.pi * (880 if neu else 330) * t) * np.hanning(len(t)) * .12; setz(y, np.stack([z, z], 1), q)
    return y
def paar(titel, alt, neu):
    if alt is not None: teile.append(ton(False)); dazu("VORHER " + titel, alt)
    teile.append(ton(True)); dazu("NACHHER " + titel, neu)


y = alt_wind(5)
for t in np.arange(.3, 4.8, .52): setz(y, alt_schritt(1.4), t)
z = leer(21)
for i, b in enumerate(("pflaster", "asphalt", "kies", "gras", "metall", "fliesen")): gang(z, b, "gehen", .2 + i * 3.5, 3.3 + i * 3.5, .53, -4)
paar("Gehen (neu: Pflaster, Asphalt, Kies, Gras, Metallgitter, Fliesen je 3,5 s)", y, z)
y = alt_wind(4)
for t in np.arange(.3, 3.8, .33): setz(y, alt_schritt(4.5), t)
z = leer(10.5); gang(z, "pflaster", "rennen", .2, 3.3, .34, -2); gang(z, "platten", "schleichen", 3.7, 6.8, .7, -14); gang(z, "platten", "gehen", 7.2, 10.2, .53, -4, True)
for i in range(9): setz(z, f("atem_schnell_%s_%d" % ("ein" if i % 2 == 0 else "aus", i % 6 + 1)), .4 + i * .42, -20)
paar("Rennen mit Atem, Schleichen, Nässe", y, z)
paar("Regen (neu: Platz, dann unter Dach mit Fallrohr)", rampe(lade(os.path.join(HIER, "..", "play", "sound", "Regen_Loop.wav"))[:6 * SR]),
     rampe(np.concatenate([loop("regen_pflaster", 6, 0) + loop("regen_pfuetze", 6, -10), loop("regen_dach", 5, -2) + loop("regen_rinne", 5, -9) + loop("regen_pflaster", 5, -12)])))
def taube(q, e):
    y = leer(11)
    for t, n in ((.2, "Gurren4"), (3.9, "Gurren2"), (6.4, "Abflug2"), (8.3, "Abflug1"), (10, "Landung")):
        setz(y, q(n), t, (6 if "Gurren" in n else -3) + e)
    return y
paar("Tauben: Gurren, Auffliegen, Landen", taube(lambda n: lade(os.path.join(ALT, "Taube_%s.wav" % n)), 0), taube(lambda n: f("Taube_" + n), 0))
# Stadt, Aktionen, Roller: vorher in Unreal stumm
G = 8
z = loop("grund_tag", 24, L["grund_tag"] + G) + loop("menschen_dicht", 24, L["menschen_dicht"] + G) * linie([(0, 1), (9, 1), (14, .2), (24, .2)], 24) + loop("verkehr_fern", 24, L["verkehr_fern"] + G) \
    + loop("cafe", 24, -8) * linie([(0, 0), (4, 1), (8, 1), (12, 0), (24, 0)], 24) + loop("brunnen", 24, -6) * linie([(0, 0), (12, 0), (15, 1), (18, 0), (24, 0)], 24)
setz(z, f("stadtbahn_1"), 5, 0, -.4); setz(z, f("auto_vorbei_2"), 16, -5, .4); setz(z, f("rollkoffer_1"), 2, -9, .5); setz(z, f("fahrradklingel_1"), 19, -10, -.5); setz(z, f("glocke_fern"), 20.5, -6)
gang(z, "platten", "gehen", .3, 23, .54, -6); paar("Kröpcke tags (vorher: stumm): dichter Platz, Café, Stadtbahn, Brunnen, Auto, Glocke", None, rampe(z))
z = loop("grund_nacht", 10, -8) + loop("verkehr_fern", 10, -16) + loop("wind_stadt", 10, -14); setz(z, f("ubahn_1"), 2, -8); gang(z, "pflaster", "gehen", .3, 9.6, .56, -8); paar("Nacht mit U-Bahn unter dem Platz", None, rampe(z))
# Roller: 0 -> 20 km/h -> Bremsen
d = 15; v = linie([(0, 0), (1.5, 0), (6.5, 20), (10.5, 20), (13, 0), (15, 0)], d)[:, 0]; x = v / 10
def fahr(n, r, amp):
    s = f(n); i = np.cumsum(r) % (len(s) - 1); return np.stack([np.interp(i, np.arange(len(s)), s[:, k]) for k in (0, 1)], 1) * amp[:, None]
an = np.minimum(1, v / 2.9); gas = linie([(0, 0), (1.5, 1), (6.5, 1), (7, .4), (10.4, .4), (10.5, 0), (15, 0)], d)[:, 0]
z = fahr("roller_motor_last", np.maximum(.18, x), an * gas * (.55 + .3 * x) * db(L["roller_motor_last"] + 10)) + fahr("roller_motor_frei", np.maximum(.18, x), an * (1 - .6 * gas) * db(L["roller_motor_frei"] + 10))
pf = linie([(0, 0), (8, 0), (8.2, 1), (15, 1)], d)[:, 0]
z += fahr("roller_reifen_asphalt", .55 + .45 * x, an * (.25 + .5 * x) * (1 - pf) * db(L["roller_reifen"] + 10)) + fahr("roller_reifen_pflaster", np.maximum(.18, x), an * (.25 + .5 * x) * pf * 1.2 * db(L["roller_reifen"] + 10))
z += fahr("roller_klappern", .9 + .1 * x, an * x * .6 * (.18 + .8 * pf) * db(L["roller_klappern"] + 10)) + fahr("roller_bremse", .6 + .4 * x, an * linie([(0, 0), (10.5, 0), (10.6, 1), (15, 1)], d)[:, 0] * db(L["roller_bremse"] + 10))
setz(z, f("roller_staender_1"), .4, -8); setz(z, f("roller_klingel_1"), 9.2, -5); setz(z, f("roller_staender_2"), 14, -8)
paar("Roller: Ständer, Anfahren auf Asphalt, Pflaster ab 20 km/h, Klingel, Bremsen", None, z)
z = leer(12); setz(z, f("grappler_schuss_1"), .2, -3); setz(z, loop("grappler_spule", .5, -8), .25); setz(z, f("grappler_haken_1"), .7, -4); setz(z, f("grappler_seil_1"), .8, -10); setz(z, rampe(loop("grappler_winde", 2.4, -9), .1, .2), 1.1)
setz(z, f("grappler_loesen_1"), 3.6, -7); setz(z, f("whoosh_1"), 3.6, -12); setz(z, rampe(loop("wind_kopf", 1.6, -6), .5, .1), 3.6); setz(z, f("landung_pflaster_1"), 5.2, -4); setz(z, f("atem_keuchen_aus_1"), 5.3, -16)
setz(z, rampe(loop("rutschen_stein", 1.4, -5), .05, .6), 6.6); setz(z, f("gelaender_griff_1"), 8.4, -8); setz(z, rampe(loop("rutschen_gelaender", 1.2, -7), .1, .3), 8.6)
for i, n in enumerate(("ui_hover", "ui_klick", "ui_auf", "scan_welle")): setz(z, f(n), 10 + i * .35, -10)
paar("Grappler, Landung, Rutschen, Geländer, Menü, Scan", None, z)
y = np.concatenate(teile); a = np.abs(y).max(1); g = np.minimum(1, db(-1.5) / np.maximum(a, 1e-9)); m = int(.004 * SR) | 1; g = minimum_filter1d(g, 2 * m + 1); w = np.hanning(2 * m + 1); w /= w.sum()
print("Spitze vor Begrenzer %.1f dBFS, begrenzt in %.2f %% der Zeit" % (20 * np.log10(a.max()), 100 * (g < .999).mean())); y *= np.convolve(np.pad(g, m, mode="edge"), w, "valid")[:, None]
os.makedirs(AUS, exist_ok=True); t = os.path.join(AUS, "_hp.wav"); wavfile.write(t, SR, (np.clip(y, -1, 1) * 32767).astype(np.int16)); z = os.path.join(AUS, "hoerprobe_vorher_nachher")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", t, "-b:a", "256k", z + ".mp3"], check=True); os.remove(t)
open(z + ".txt", "w", encoding="utf-8").write("Ein tiefer Ton = vorher, zwei hohe Töne = nachher\n" + "\n".join("%d:%04.1f  %s" % (k // 60, k % 60, q) for k, q in kap) + "\n"); print(open(z + ".txt", encoding="utf-8").read(), "Länge %.0f s" % (len(y) / SR))

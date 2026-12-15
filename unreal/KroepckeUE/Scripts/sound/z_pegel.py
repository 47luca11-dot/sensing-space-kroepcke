# roh/*.wav -> fertig/*.wav (48 kHz, 16 Bit mit Dither): einheitliche Pegel, Begrenzer, Loop-Naht-Prüfung, messwerte.json
# Liegt unter echt/<name>.wav eine echte Aufnahme (CC0 o. ä.), ersetzt sie die Synthese gleichen Namens.
import sys, glob
from klang import *
from scipy.ndimage import minimum_filter1d
LOOP = ("regen_", "wind_", "brunnen", "menschen_", "cafe", "verkehr_fern", "grund_", "ubahn_eingang", "roller_motor", "roller_reifen", "roller_klappern", "roller_bremse", "rutschen_", "grappler_spule", "grappler_winde")
# Ziel: Loops in LUFS (K-bewertet), Einzelklänge: lautestes 50-ms-Fenster K-bewertet in dBFS
Z_LOOP, Z_EINZEL = -23.0, -15.0
TAUBE = {"Taube_Gurren": -30.0, "Taube_Abflug": -20.0, "Taube_Flattern": -24.0, "Taube_Landung": -24.0}      # RMS-Ziele der Tauben-Sitzung


def k_bew(x):
    x = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0)
    return signal.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], x, axis=0)


def mom(x, w=.05):
    e = (k_bew(x) ** 2).reshape(len(x), -1).sum(1); m = min(len(e), N(w)); c = np.cumsum(np.concatenate([[0], e])); return 10 * np.log10((c[m:] - c[:-m]).max() / m + 1e-12)


def spitze(x): return 20 * np.log10(np.abs(signal.resample_poly(x, 4, 1, axis=0)).max() + 1e-9)


def grenze(x, lim, loop):
    a = np.abs(x).reshape(len(x), -1).max(1); g = np.minimum(1, lim / np.maximum(a, 1e-9))
    if g.min() >= 1: return x
    m = N(.003) | 1; md = "wrap" if loop else "nearest"; g = minimum_filter1d(g, m * 2 + 1, mode=md); w = np.hanning(m * 2 + 1); w /= w.sum(); g = np.convolve(np.pad(g, m, mode="wrap" if loop else "edge"), w, "valid")
    return x * (g if x.ndim == 1 else g[:, None])


def main(filt):
    d = {}; ziel = os.path.join(HIER, "fertig"); mj = os.path.join(HIER, "messwerte.json")
    if filt and os.path.exists(mj): d = json.load(open(mj, encoding="utf-8"))
    namen = sorted({os.path.basename(f)[:-4] for f in glob.glob(os.path.join(ROH, "*.wav")) + glob.glob(os.path.join(HIER, "echt", "*.wav"))})
    for n in namen:
        if filt and not any(n.startswith(q) for q in filt): continue
        e = os.path.join(HIER, "echt", n + ".wav"); sr, x = wavfile.read(e if os.path.exists(e) else os.path.join(ROH, n + ".wav"))
        if x.dtype == np.int16: x = x / 32768.
        x = x.astype(float)
        if sr != SR: x = signal.resample_poly(x, SR, sr, axis=0)
        loop = n.startswith(LOOP); x = x - x.mean(0)
        for _ in range(4):
            t = next((v for k, v in TAUBE.items() if n.startswith(k)), None)
            if t is not None: p = t - 10 * np.log10((x ** 2).mean())
            elif loop: p = Z_LOOP - (10 * np.log10((k_bew(np.concatenate([x[-N(1):], x]))[N(1):] ** 2).reshape(len(x), -1).sum(1).mean()) - .691)
            else: p = Z_EINZEL - mom(x)
            x = grenze(x * db(p), db(-1.6 if t is None else -2.8), loop)
        naht = 0.0
        if loop:                                                         # Sprung an der Naht im Verhältnis zu den üblichen Sample-Sprüngen (99,9-%-Wert); < 1 = unauffällig
            dd = np.abs(np.diff(x, axis=0)); naht = float(np.abs(x[0] - x[-1]).max() / (np.quantile(dd, .999) + 1e-9))
        y = x + (rng.random(x.shape) - rng.random(x.shape)) / 32768; wavfile.write(os.path.join(ziel, n + ".wav"), SR, np.clip(np.round(y * 32767), -32768, 32767).astype(np.int16))
        sp = spitze(x)
        d[n] = dict(dauer=round(len(x) / SR, 3), kanaele=1 if x.ndim == 1 else x.shape[1], loop=loop, spitze_dbtp=round(sp, 2), rms_db=round(10 * np.log10((x ** 2).mean()), 2), mom50_db=round(mom(x), 2), naht=round(naht, 3), echt=os.path.exists(e))
    json.dump(d, open(mj, "w", encoding="utf-8"), indent=0)
    v = list(d.values()); print(len(d), "Dateien | max True Peak %.2f dBTP | Loops %d, schlechteste Naht %.2f | Einzel mom50 %.1f..%.1f" % (max(a["spitze_dbtp"] for a in v), sum(a["loop"] for a in v), max(a["naht"] for a in v), min(a["mom50_db"] for a in v if not a["loop"]), max(a["mom50_db"] for a in v if not a["loop"])))
    for n in d:
        if d[n]["spitze_dbtp"] > -1 or d[n]["naht"] > 1: print("PRÜFEN", n, d[n])


main(sys.argv[1:])

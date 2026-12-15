# Eigene Handy-Aufnahmen der Figuren -> Einzelklänge (Ziel echt/, danach python z_pegel.py <figur>_ hell_):
#   <figur>_schritt_gehen_1..8, <figur>_schritt_rennen_1..8, <figur>_atem_sprint_1..N
# Ablauf: Hochpass, Rauschprofil abziehen (Hintergrund weg), Klick/Halte-Trennung (Median über Zeit bzw. Frequenz),
# Schritte aus dem Klick-Anteil, Atem aus dem Halte-Anteil; Pegel wie der Bestand: lautestes 50-ms-Fenster = -15 dBFS.
# Schritte: zweiter, feiner Durchgang (512er-Fenster, sanfterer Rauschabzug) für knackigen Anschlag, dann EQ "hell":
# Körperschall-Wumms unter 300 Hz zurück, Sohlen-Klack um 3 kHz und Luft über 6 kHz hoch, danach Rauschfahne ausblenden
# (Handy am Körper + WhatsApp klingen sonst dumpf).
# Aufruf: python figur_aufnahme.py <figur> <quelle.wav> <zielordner>     Figuren: siehe PROFIL; Quellen in echt/quelle/
#         python figur_aufnahme.py --hell <roh-ordner>                  (helle Bodenschicht hell_<boden>_<gang>_1..4 aus roh/schritt_*)
import sys, os, json, numpy as np
from scipy.io import wavfile
from scipy import signal
from scipy.ndimage import median_filter, uniform_filter1d

SR = 48000; N = 2048; HOP = 256
# Abschnitte in Sekunden der Quelle. rennen=None: Aufnahme hat keinen Sprint -> kurze, harte Fassung der Gehschritte.
PROFIL = {
    "luca": dict(quelle="luca_aufnahme_2026-12-04.m4a", gehen=[(0.4, 16.5)], rennen=[(17.0, 26.8), (32.0, 41.6)],
                 atem=[(17.0, 26.8), (32.0, 41.6)], atem_anz=10, gehen_aus="sauber"),
    "mo": dict(quelle="mo_aufnahme_2026-12-04.ogg", gehen=[(5.2, 25.9)], rennen=None, atem=[(0.0, 5.3)], atem_anz=4,
               gehen_aus="klick"),        # Mo: durchgehendes Rumpeln 300-700 Hz -> Schritte aus dem Klick-Anteil
}
GANG = dict(gehen=dict(abst=.38, lang=.30, halte=.13, tau=.05), rennen=dict(abst=.22, lang=.17, halte=.07, tau=.035))


def lade(f):
    sr, x = wavfile.read(f); x = x.astype(np.float64)
    x = x / (32768 if np.abs(x).max() > 1.5 else 1)
    if x.ndim > 1: x = x.mean(1)
    if sr != SR: x = signal.resample_poly(x, SR, sr)
    return x


def trennen(x, n=N, hop=HOP, staerke=1.6, boden_db=-28):
    """-> (klick, halten, sauber, t, f, Mklick, Mhalten): Hintergrund abgezogen, dann Klick-/Halte-Anteil"""
    x = signal.sosfiltfilt(signal.butter(4, 75, "hp", fs=SR, output="sos"), x)
    f, t, Z = signal.stft(x, SR, nperseg=n, noverlap=n - hop); M = np.abs(Z)
    # Rauschprofil: 15. Perzentil je Frequenz über die ganze Aufnahme; weiche Subtraktion mit Boden
    R = np.percentile(M, 15, axis=1, keepdims=True)
    g = np.maximum(10 ** (boden_db / 20), 1 - staerke * (R / (M + 1e-12)))
    g = median_filter(g, size=(3, 3))
    Zc = Z * g; Mc = np.abs(Zc)
    H = median_filter(Mc, size=(1, max(3, int(.165 * SR / hop)) | 1))       # über ~165 ms gehalten: Atem
    P = median_filter(Mc, size=(max(3, int(960 / (SR / n))) | 1, 1))        # über ~1 kHz breit, kurz: Schrittklick
    mk = P ** 2 / (P ** 2 + H ** 2 + 1e-18)
    inv = lambda Y: signal.istft(Y, SR, nperseg=n, noverlap=n - hop)[1]
    return inv(Zc * mk), inv(Zc * (1 - mk)), inv(Zc), t, f, Mc * mk, Mc * (1 - mk)


def eq_hell(y):
    """Phasenfreier EQ: -9 dB unter 200 Hz (bis 450 Hz auslaufend), +8 dB Glocke bei 3,2 kHz (~2 Oktaven), +4 dB über 6-9 kHz"""
    p = 4096; z = np.pad(y, p); F = np.fft.rfftfreq(len(z), 1 / SR); lf = np.log2(np.maximum(F, 1))
    d = -9 * np.clip((np.log2(450) - lf) / (np.log2(450) - np.log2(200)), 0, 1)
    d += 8 * np.exp(-.5 * ((lf - np.log2(3200)) / .9) ** 2)
    d += 4 * np.clip((lf - np.log2(6000)) / (np.log2(9000) - np.log2(6000)), 0, 1)
    return np.fft.irfft(np.fft.rfft(z) * 10 ** (d / 20), len(z))[p:-p]


def in_ab(tt, ab): return any(a <= tt <= b for a, b in ab)


def onsets(Mk, f, t, abst):
    band = ((f > 90) & (f < 1500), (f > 1500) & (f < 9000))
    E = sum(np.log10((Mk[b] ** 2).sum(0) + 1e-14) for b in band)
    o = np.maximum(0, np.diff(E, prepend=E[0])); o = uniform_filter1d(o, 2)
    pk, _ = signal.find_peaks(o, distance=max(1, int(abst * SR / HOP)))
    return [(t[i], o[i]) for i in pk]


def pegel50(y):
    k = int(.05 * SR); e = np.sqrt(uniform_filter1d(y ** 2, k)); return 20 * np.log10(e.max() + 1e-12)


def abklingen(y, halte, tau, vor=.02):
    """nach Anschlag + halte (s) exponentiell ausblenden: Rauschfahne hinter dem Schritt weg"""
    t = np.arange(len(y)) / SR; return y * np.exp(-np.maximum(0, t - vor - halte) / tau)


def fertig(y, ziel=-15.0, hp=0):
    if hp: y = signal.sosfiltfilt(signal.butter(4, hp, "hp", fs=SR, output="sos"), np.pad(y, 2400, mode="reflect"))[2400:-2400]
    y = y - y.mean(); n = len(y); a = int(.004 * SR); b = int(min(.08, n / SR / 3) * SR)
    w = np.ones(n); w[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; w[n - b:] = np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    y = y * w; y = y * 10 ** ((ziel - pegel50(y)) / 20)
    s = np.abs(y).max()
    if s > 10 ** (-1 / 20): y = y * 10 ** (-1 / 20) / s       # Spitze höchstens -1 dBFS
    return y


def schritte(y, kand, ab, anz, vor, lang):
    """Kandidaten im Abschnitt, stärkste zuerst; tiefe (Fuß) Anteile und sauberes Abklingen zählen mit, keine Nachbarn im Fenster"""
    k = [(tt, s) for tt, s in kand if in_ab(tt, ab) and in_ab(tt + lang, ab)]
    gut = []
    for tt, s in k:
        i = int((tt - vor) * SR); j = int((tt + lang) * SR); z = y[i:j]
        lo = signal.sosfilt(signal.butter(2, [90, 900], "bp", fs=SR, output="sos"), z)
        el = 10 * np.log10((lo[: int(.07 * SR)] ** 2).mean() + 1e-14)
        rest = 10 * np.log10((z[int((vor + .09) * SR):] ** 2).mean() + 1e-14); kopf = 10 * np.log10((z[: int((vor + .06) * SR)] ** 2).mean() + 1e-14)
        gut.append(dict(t=round(float(tt), 3), s=float(s), lo=el, abkl=kopf - rest, i=i))
    if not gut: return []
    lo_m = np.median([g["lo"] for g in gut])
    for g in gut: g["wert"] = g["s"] + .08 * (g["lo"] - lo_m) + .05 * min(g["abkl"], 15)
    gut.sort(key=lambda g: -g["wert"]); aus = []
    for g in gut:
        if all(abs(g["t"] - a["t"]) > .18 for a in aus): aus.append(g)
        if len(aus) == anz: break
    return sorted(aus, key=lambda g: g["t"])


def atemzuege(h, ab, anz, anteil=.45):
    """Atemstöße im Halte-Anteil: 1-8 kHz-Hüllkurve (60 ms) über Schwelle, 0,16-1,1 s lang, ohne Überlappung"""
    b = signal.sosfiltfilt(signal.butter(4, [1000, 8000], "bp", fs=SR, output="sos"), h)
    k = int(.06 * SR); e = 10 * np.log10(uniform_filter1d(b ** 2, k) + 1e-14)[:: 240]; tt = np.arange(len(e)) * 240 / SR
    m = np.array([in_ab(q, ab) for q in tt]); boden = np.percentile(e[m], 25); spitze = np.percentile(e[m], 97)
    schw = boden + anteil * (spitze - boden); an = (e > schw) & m
    zuege = []; i = 0
    while i < len(an):
        if an[i]:
            j = i
            while j < len(an) and an[j]: j += 1
            a, z = tt[i], tt[j - 1]
            if .16 <= z - a <= 1.1:
                g = e[i:j].max(); i0, j0 = i, j                  # Ränder bis 14 dB unter dem Gipfel ausdehnen
                while i0 > 0 and e[i0] > g - 14 and tt[i] - tt[i0] < .2: i0 -= 1
                while j0 < len(e) - 1 and e[j0] > g - 14 and tt[j0] - tt[j - 1] < .3: j0 += 1
                zuege.append(dict(a=round(float(tt[i0]), 3), z=round(float(tt[j0]), 3), g=float(g - boden)))
            i = j
        else: i += 1
    zuege.sort(key=lambda d: -d["g"]); aus = []
    for d in zuege:
        if all(d["z"] <= a["a"] or d["a"] >= a["z"] for a in aus): aus.append(d)
        if len(aus) == anz: break
    return sorted(aus, key=lambda d: d["a"])


HELL_BODEN = ("pflaster", "platten", "asphalt", "beton", "fliesen")


def helle_schicht(roh):
    """Nur das Helle (über 1,2 kHz: Sohle, Grus, Kanten) der Spiel-Schritte je Boden, wird leise unter die Aufnahme-Schritte gelegt"""
    sos = signal.butter(4, 1200, "hp", fs=SR, output="sos"); k = 0
    for b in HELL_BODEN:
        for gang in ("gehen", "rennen"):
            for i in range(1, 5):
                y = lade(os.path.join(roh, "schritt_%s_%s_%d.wav" % (b, gang, i)))
                y = signal.sosfiltfilt(sos, y); y = y / max(1e-9, np.abs(y).max()) * .7
                wavfile.write(os.path.join(roh, "hell_%s_%s_%d.wav" % (b, gang, i)), SR, y.astype(np.float32)); k += 1
    print("helle Schicht:", k, "Dateien")


def schreibe(ziel, name, z): wavfile.write(os.path.join(ziel, name + ".wav"), SR, (z * 32767).astype(np.int16))


def main():
    if sys.argv[1] == "--hell": return helle_schicht(sys.argv[2])
    figur, quelle, ziel = sys.argv[1], sys.argv[2], sys.argv[3]; P = PROFIL[figur]; os.makedirs(ziel, exist_ok=True)
    x = lade(quelle); klick, halten, sauber, t, f, Mk, Mh = trennen(x)
    n = min(len(x), len(klick)); klick, halten, sauber = klick[:n], halten[:n], sauber[:n]
    # feiner Durchgang nur für den Klang der Schritte (Auswahl bleibt beim groben Durchgang)
    fk, fh, fs_, *_ = trennen(x, 512, 128, 1.1, -20); fk, fh, fs_ = (np.pad(a, (0, max(0, n - len(a))))[:n] for a in (fk, fh, fs_))
    klang = dict(sauber=fs_, klick=fk + .25 * fh); grob = dict(sauber=sauber, klick=klick + .25 * halten)   # Auswahl: grob, Klang: fein
    bericht = dict(figur=figur, quelle=os.path.basename(quelle), klaenge={})
    plan = [("gehen", P["gehen"], P["gehen_aus"], "gehen"), ("rennen", P["rennen"] or P["gehen"], "klick" if P["rennen"] else P["gehen_aus"],
                                                              "rennen" if P["rennen"] else "gehen")]
    for gang, ab, aus, wahl in plan:
        G = GANG[gang]; W = GANG[wahl]
        for q, g in enumerate(schritte(grob[aus], onsets(Mk, f, t, W["abst"]), ab, 8, .02, W["lang"]), 1):
            i = g["i"]; j = i + int((.02 + G["lang"] - .02) * SR) + int(.02 * SR)
            z = fertig(abklingen(eq_hell(klang[aus][i:j].copy()), G["halte"], G["tau"]), hp=110)
            name = "%s_schritt_%s_%d" % (figur, gang, q); schreibe(ziel, name, z)
            bericht["klaenge"][name] = dict(von=round(i / SR, 3), bis=round(j / SR, 3), aus=aus + ("" if wahl == gang else ", aus Gehschritt gekürzt"))
    for q, a in enumerate(atemzuege(halten, P["atem"], P["atem_anz"], P.get("atem_schwelle", .45)), 1):
        name = "%s_atem_sprint_%d" % (figur, q); i, j = int(a["a"] * SR), int(a["z"] * SR)
        schreibe(ziel, name, fertig(halten[i:j].copy(), hp=380))
        bericht["klaenge"][name] = dict(von=a["a"], bis=a["z"], aus="halten", abstand_db=round(a["g"], 1))
    json.dump(bericht, open(os.path.join(ziel, "_%s_bericht.json" % figur), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for k, v in bericht["klaenge"].items(): print(k, v)


if __name__ == "__main__":
    main()

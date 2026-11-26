# Scan-treues Nachbessern einer fertigen Splat-Figur (ohne Blender, nur numpy + scipy). Kein Splat wird verschoben, ersetzt oder
# gelöscht (Anzahl bleibt -> <id>_skin.bin passt weiter); nur Ausreißer-Farben werden zur Umgebung gezogen bzw. Streupunkte ausgeblendet.
#   python figur_nachbessern.py <in_splats.ply> <out_splats.ply> --skin <id>_skin.bin --joints <id>_skin.json [--bericht <json>]
#
#   1) Hinterkopf: helle/hautfarbene Flecken im Haar (Gegenlicht, Kopfhaut schimmert durch) -> zur Haarfarbe, SH-Rest gedämpft
#   2) Streupunkte: einzelne, schwach deckende Splats ohne Nachbarn (fransige Ränder an Armen/Händen/Haar) -> unsichtbar
#   3) Nackte Arme: einzelne sehr dunkle bzw. sehr helle Sprenkel -> halb zum Median ihrer Nachbarn (Hautstruktur bleibt)
# Zuordnung Kopf/Arm über die Skin-Gewichte (spine.005/.006 bzw. Arm-/Handknochen).
import sys, json, argparse, os
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import splat_werkzeug as SW

ap = argparse.ArgumentParser()
ap.add_argument("ply"); ap.add_argument("out"); ap.add_argument("--skin", required=True); ap.add_argument("--joints", required=True)
ap.add_argument("--bericht"); ap.add_argument("--ohne", default="", help="kommagetrennt: kopf,streu,arme")
ap.add_argument("--nur", default="", help="kommagetrennt: nur diese Schritte (kopf,streu,arme,kleidung,rueckseite,arm_kontur,arm_rund,arm_dicke,arm_sh)")
o = ap.parse_args(); OHNE = set(filter(None, o.ohne.split(",")))
ALLE = {"kopf", "streu", "arme", "kleidung", "rueckseite", "arm_kontur", "arm_rund", "arm_sh"}
if o.nur: OHNE |= ALLE - set(o.nur.split(","))
else: OHNE |= {"arm_rund"}                                   # arm_rund nur auf ausdrücklichen Wunsch (Finger werden Klumpen)

props, a = SW.lesen(o.ply)
G = SW.pos(props, a); P = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1)          # glTF -> Blender (Z oben, vorn = -Y)
C = np.clip(SW.farbe(props, a), 0, 1); OP = SW.deckkraft(props, a)
DC = np.array(SW.spalten(props, "f_dc_0", "f_dc_1", "f_dc_2")); RR = np.array([props.index(p) for p in props if p.startswith("f_rest_")])
iop = props.index("opacity")
J = json.load(open(o.joints))["joints"]
raw = np.fromfile(o.skin, np.uint8).reshape(-1, 8); idx = raw[:, :4].astype(int); wt = raw[:, 4:] / 255.0
assert len(raw) == len(P), (len(raw), len(P))
def gewicht(pred): m = np.array([pred(n) for n in J]); return (wt * m[idx]).sum(1)
ARM = ("upper_arm", "forearm", "hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky")
w_kopf = gewicht(lambda n: n in ("spine.005", "spine.006"))
w_arm = gewicht(lambda n: n.split(".")[0] in ARM)
lum = C.mean(1); rep = {}
def farbe_setzen(ix, neu, sh_faktor=None):
    a[np.ix_(ix, DC)] = (neu - 0.5) / SW.SH0; C[ix] = neu
    if sh_faktor is not None and len(RR): a[np.ix_(ix, RR)] *= sh_faktor

# 1) Hinterkopf
if "kopf" not in OHNE:
    kopf = (w_kopf > 0.5) & (OP > 0.05)
    if kopf.sum() > 200:
        cy = float(np.median(P[kopf, 1])); cz = float(np.median(P[kopf, 2]))
        hinten = kopf & (P[:, 1] > cy + 0.01) & (P[:, 2] > cz - 0.06)             # hintere Kopfhälfte, ab Ohrhöhe
        ch = C[hinten]; lh = lum[hinten]
        haar = np.median(ch[lh <= np.percentile(lh, 60)], 0); lhaar = float(haar.mean())
        sat = (C.max(1) - C.min(1)) / np.maximum(C.max(1), 1e-6)
        hell = hinten & (lum > max(lhaar + 0.12, float(np.percentile(lh, 60)) + 0.10))
        haut = hinten & (C[:, 0] > C[:, 1]) & (C[:, 1] > C[:, 2]) & (sat > 0.25) & (lum > lhaar + 0.06)
        ix = np.where(hell | haut)[0]
        farbe_setzen(ix, 0.3 * C[ix] + 0.7 * haar, 0.3)
        rep["hinterkopf"] = dict(kopf_hinten=int(hinten.sum()), beruhigt=int(len(ix)), haarfarbe=[round(float(x), 3) for x in haar])

# 2) Streupunkte
T = cKDTree(P)
if "streu" not in OHNE:
    deckend = OP > 0.3
    Td = cKDTree(P[deckend])
    n_nah = Td.query_ball_point(P, 0.012, return_length=True) - deckend.astype(int)   # deckende Nachbarn im Umkreis von 1,2 cm
    streu = (n_nah < 2) & (OP < 0.6)
    a[streu, iop] = -9.0
    rep["streupunkte_ausgeblendet"] = int(streu.sum())

# 3) Arm-Sprenkel
if "arme" not in OHNE:
    arm = np.where((w_arm > 0.6) & (OP > 0.2))[0]
    if len(arm) > 100:
        Ta = cKDTree(P[arm]); _, nb = Ta.query(P[arm], k=min(25, len(arm)))
        med = np.median(lum[arm][nb], 1); medc = np.median(C[arm][nb], 1)
        dunkel = lum[arm] < 0.62 * med; hell = lum[arm] > 1.35 * med + 0.03
        sel = dunkel | hell; ix = arm[sel]
        farbe_setzen(ix, 0.5 * C[ix] + 0.5 * medc[sel])
        rep["arm_sprenkel"] = dict(armsplats=int(len(arm)), dunkel=int(dunkel.sum()), hell=int(hell.sum()))

# 4) Kleidung (Rumpf + Beine, ohne Kopf/Arme): helle/dunkle Ausreißer (Himmels-/Gegenlicht-Reflexe) halb zum Nachbar-Median
if "kleidung" not in OHNE:
    kl = np.where((w_kopf < 0.3) & (w_arm < 0.3) & (OP > 0.2))[0]
    if len(kl) > 200:
        Tk = cKDTree(P[kl]); _, nb = Tk.query(P[kl], k=min(30, len(kl)))
        med = np.median(lum[kl][nb], 1); medc = np.median(C[kl][nb], 1)
        sat = (C.max(1) - C.min(1)) / np.maximum(C.max(1), 1e-6); msat = np.median(sat[kl][nb], 1)
        dunkler_stoff = med < 0.15                                               # schwarzes Shirt: schon mittlere Grauflecken fallen auf
        hell = (lum[kl] > np.where(dunkler_stoff, 1.30 * med + 0.025, 1.45 * med + 0.04)) | (sat[kl] > msat + 0.25)
        dunkel = np.zeros(len(kl), bool)                                         # dunkle Splats auf dunklem Stoff sind echt (schwarzes Shirt)
        sel = hell; ix = kl[sel]
        farbe_setzen(ix, 0.4 * C[ix] + 0.6 * medc[sel], 0.5)
        rep["kleidung_sprenkel"] = dict(splats=int(len(kl)), hell=int(hell.sum()), dunkel=int(dunkel.sum()))

# 5) Rückseite an Vorderseite angleichen (je Höhenband 10 cm, Rumpf und Beine getrennt): Mittelwert der Rückseiten-Farbe auf den der
#    Vorderseite verschieben (Gegenlicht/Himmel hat die Rückseite im Scan aufgehellt/vergrünt); Streuung bleibt -> Textur bleibt.
if "rueckseite" not in OHNE:
    w_bein = gewicht(lambda n: n.split(".")[0] in ("thigh", "shin"))
    n_ang = 0
    for name, m0 in (("rumpf", (w_kopf < 0.3) & (w_arm < 0.3) & (w_bein < 0.5)), ("beine", (w_bein > 0.5))):
        m0 = m0 & (OP > 0.2)
        if m0.sum() < 500: continue
        for z0 in np.arange(P[m0, 2].min(), P[m0, 2].max(), 0.10):
            band = m0 & (P[:, 2] >= z0) & (P[:, 2] < z0 + 0.10)
            if band.sum() < 200: continue
            ym = float(np.median(P[band, 1])); vorn = band & (P[:, 1] < ym - 0.02); hint = band & (P[:, 1] > ym + 0.02)
            if vorn.sum() < 60 or hint.sum() < 60: continue
            d = np.median(C[vorn], 0) - np.median(C[hint], 0)
            if np.abs(d).max() < 0.02 or d.mean() > 0: continue                 # nur abdunkeln (Gegenlicht hellt hinten auf), nie aufhellen
            # weich: volle Verschiebung hinten, nichts an der Seite (Übergang über 4 cm um die Mitte)
            ix = np.where(band & (P[:, 1] > ym - 0.02))[0]; t = np.clip((P[ix, 1] - (ym - 0.02)) / 0.04, 0, 1)[:, None]
            farbe_setzen(ix, np.clip(C[ix] + t * d * 0.85, 0, 1)); n_ang += len(ix)
    rep["rueckseite_angeglichen"] = n_ang

# 7) Arm-Silhouette glätten: je Armabschnitt (2 cm entlang der Hauptachse der Armpunkte) den Hautradius bestimmen; Splats, die mehr als
#    8 mm darüber hinausragen, ausblenden (fransiger Rand), lange flache Splats auf max. 7 mm kürzen (wirken im Spiel als Schuppen)
if "arm_kontur" not in OHNE:
    sc_i = np.array(SW.spalten(props, "scale_0", "scale_1", "scale_2"))
    aus = 0; gek = 0
    for seite in (1, -1):
        m = np.where((w_arm > 0.6) & (seite * P[:, 0] > 0.08))[0]
        if len(m) < 300: continue
        Q = P[m]; c0 = Q.mean(0); _, _, vt = np.linalg.svd(Q - c0, full_matrices=False); ax = vt[0]
        t = (Q - c0) @ ax; rad = np.linalg.norm((Q - c0) - np.outer(t, ax), axis=1)
        # Achse lokal nachführen: Mittelpunkt je Abschnitt
        bins = np.arange(t.min(), t.max() + 0.02, 0.02); bi = np.clip(np.digitize(t, bins) - 1, 0, len(bins) - 1)
        for b in np.unique(bi):
            sel = bi == b
            if sel.sum() < 20: continue
            mid = Q[sel].mean(0); mid = mid - ((mid - c0) @ ax) * ax + ((Q[sel] - c0) @ ax).mean() * ax
            r = np.linalg.norm((Q[sel] - mid) - np.outer((Q[sel] - mid) @ ax, ax), axis=1)
            deck = OP[m][sel] > 0.4
            if deck.sum() < 10: continue
            haut = float(np.percentile(r[deck], 80))
            raus = r > haut + 0.008
            a[m[sel][raus], props.index("opacity")] = -9.0; aus += int(raus.sum())
        S3 = np.exp(a[np.ix_(m, sc_i)]); lang = (S3.max(1) > 0.007) & (S3.max(1) > 3 * S3.min(1))
        S3[lang] = np.minimum(S3[lang], 0.007); a[np.ix_(m, sc_i)] = np.log(S3); gek += int(lang.sum())
    rep["arm_kontur"] = dict(ausgeblendet=aus, gekuerzt=gek)

# 8) Arme/Hände rund machen: im Scan sind Hautsplats oft papierdünne, lange Ellipsen -> im Spiel (echte Gauß-Ellipsen) seitlich
#    gesehen Schuppen mit Lücken dazwischen. Rund (alle Achsen = 0,8 x größte Achse) wirken sie wie in der Vorschau: geschlossen, ruhig.
if "arm_rund" not in OHNE:
    sc_i = np.array(SW.spalten(props, "scale_0", "scale_1", "scale_2"))
    ah = np.where((w_arm > 0.5) & (OP > 0.02))[0]
    smax = np.exp(a[np.ix_(ah, sc_i)]).max(1); r = np.clip(0.8 * smax, 0.0015, 0.008)
    a[np.ix_(ah, sc_i)] = np.log(r)[:, None]
    if "rot_0" in props:
        rc = SW.spalten(props, "rot_0", "rot_1", "rot_2", "rot_3"); a[np.ix_(ah, rc)] = [1.0, 0.0, 0.0, 0.0]
    rep["arm_rund"] = int(len(ah))

# 9) Arme (ohne Hände) nur andicken: papierdünne Splats (kleinste Achse < 40 % der größten) auf 40 % anheben – Form/Größe/Drehung
#    bleiben, seitlich gesehen entstehen aber keine Schuppen/Lücken mehr. Sanfter als arm_rund (machte Finger zu Klumpen).
if "arm_dicke" in (o.nur.split(",") if hasattr(o, "nur") and o.nur else []) :
    sc_i = np.array(SW.spalten(props, "scale_0", "scale_1", "scale_2"))
    w_hand = gewicht(lambda n: n.split(".")[0] in ("hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky"))
    ah = np.where((w_arm > 0.5) & (w_hand < 0.3))[0]
    S3 = np.exp(a[np.ix_(ah, sc_i)]); mx = S3.max(1, keepdims=True); S3 = np.maximum(S3, 0.4 * mx)
    a[np.ix_(ah, sc_i)] = np.log(S3); rep["arm_dicke"] = int(len(ah))

# 6) Arme/Hände: blickabhängige Farbe (SH-Rest) aus – trägt Boden-/Feuer-Reflexe als orangen Rand; Hautfarbe = Scan-Grundfarbe
if "arm_sh" not in OHNE and len(RR):
    ah = np.where(w_arm > 0.3)[0]; a[np.ix_(ah, RR)] = 0.0; rep["arm_sh_aus"] = int(len(ah))

SW.schreiben(o.out, props, a)
print("REPORT", json.dumps(rep))
if o.bericht: json.dump(rep, open(o.bericht, "w"), indent=1)

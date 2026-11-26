# bv12: Fremdpunkte aus dem Scan löschen (nichts hinzufügen): Schwebeteile, Boden um die Schuhe, Halo-Kleckse
import sys, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, r'C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\.claude\skills\figur-einbauen\scripts')
import splat_werkzeug as SW
QU = r'C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\figuren\bv12\bv12_person.ply'
ZI = r'C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\figuren\bv12\scan_like_luca1\bv12_person_sauber.ply'
p, a = SW.lesen(QU); P = SW.pos(p, a); O = SW.deckkraft(p, a); C = np.clip(SW.farbe(p, a), 0, 1); G = SW.groesse(p, a)
n = len(P); weg = {}
kd = cKDTree(P)
# 1) Zusammenhang (1,2 cm): nur die Hauptkomponente bleibt
pairs = kd.query_pairs(0.03, output_type="ndarray")
A = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n))
nc, lab = connected_components(A, directed=False); groesse = np.bincount(lab); haupt = groesse.argmax()
m1 = (groesse[lab] < 300) & ((G < 0.012) | (P[:, 2] > 1.7)); weg["schwebeteile"] = int(m1.sum())
# 2) vereinzelte Splats: weniger als 4 deckende Nachbarn in 2 cm
dk = cKDTree(P[O > 0.3]); cnt = np.array([len(x) for x in dk.query_ball_point(P, 0.04)])
m2 = (cnt < 4) & ~m1 & ((G < 0.012) | (P[:, 2] > 1.7)); weg["vereinzelt"] = int(m2.sum())
# 3) Boden: unter 2 cm und waagrecht > 2 cm von der Schuh-/Hosensäule (Splats 4-12 cm hoch) entfernt
saeule = P[(P[:, 2] > 0.025) & (P[:, 2] < 0.12) & (O > 0.3)]; ks = cKDTree(saeule[:, :2])
dh, _ = ks.query(P[:, :2]); m3 = (P[:, 2] < 0.02) & (dh > 0.02); weg["boden"] = int(m3.sum())
# 4) große, halbtransparente Kleckse (Halo): Größe > 2,5 cm und Deckkraft < 0,35
lum = C.mean(1); sat = (C.max(1) - C.min(1)) / np.maximum(C.max(1), 1e-6)
kopf = P[:, 2] > 1.70; dk5 = cKDTree(P[O > 0.5]); c15 = np.zeros(n, int); c15[kopf] = [len(x) for x in dk5.query_ball_point(P[kopf], 0.015)]
m4 = kopf & (lum > 0.3) & (c15 < 3); weg["halo_kopf"] = int(m4.sum())
raus = m1 | m2 | m3 | m4
print("weg", weg, "gesamt", int(raus.sum()), "von", n)
SW.schreiben(ZI, p, a[~raus]); print("geschrieben", ZI, int((~raus).sum()))
# 5) Boden-Reflexe (beige/orange) an Ärmeln und Handschuhen: Carlos trägt dort keine Haut
import json, os
KB = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'knochen_bau1.json')))
darm = np.full(n, 9.0)
for bn, (h_, t_) in KB.items():
    if not bn.startswith(("upper_arm", "forearm", "hand", "f_", "thumb", "palm")): continue
    h_, t_ = np.array(h_), np.array(t_); ab = t_ - h_; tt = np.clip(((P - h_) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    darm = np.minimum(darm, np.linalg.norm(P - (h_ + tt[:, None] * ab), axis=1))
lum = C.mean(1); warm = (C[:, 0] > C[:, 2] + 0.04) & (lum > 0.14)
m5 = (darm < 0.12) & warm & (P[:, 2] < 1.30); weg["reflex_arme"] = int(m5.sum())
# 6) helle Splitter auf der dunklen Hose (Knie bis Saum): Reflexe
m6 = (P[:, 2] > 0.13) & (P[:, 2] < 0.56) & (lum > 0.38); weg["hose_hell"] = int(m6.sum())
# 7) Haut-/Brauntöne im Haar am oberen Hinterkopf (über dem Nacken): scheinen als Flecken durch
kz = (P[:, 2] > 1.60) & (P[:, 2] < 1.82); yc = float(np.median(P[kz, 1]))
m7 = ((kz & (P[:, 1] > yc + 0.03)) | ((P[:, 2] > 1.53) & (P[:, 2] <= 1.60) & (P[:, 1] > yc + 0.045))) & (C[:, 0] > C[:, 2] + 0.05) & (lum > 0.22); weg["haut_hinterkopf"] = int(m7.sum())
raus2 = raus | m5 | m6 | m7
print("weg", weg, "gesamt", int(raus2.sum()))
SW.schreiben(ZI, p, a[~raus2]); print("geschrieben", int((~raus2).sum()))

s = open("splat_knochen.py", encoding="utf-8").read()
alt = s[s.index("liste = []"):s.index("json.dump(liste")]
neu = '''liste = []
W = np.zeros((n, len(joints)))
for k in range(4): np.add.at(W, (np.arange(n), bi[:, k]), bw[:, k])
W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
ji = {j: i for i, j in enumerate(joints)}
kopf = W[:, ji["spine_005"]] + W[:, ji["spine_006"]]
fuss = min(K[b][2] for b in ("foot_L", "foot_R")) + float(os.environ.get("KNOECHEL", "3"))
schuh = np.isin(dom, [ji[b] for b in ("foot_L", "foot_R", "toe_L", "toe_R")]) | (pos[:, 2] < fuss)
hand = np.array([bool(__import__("re").match(r"^(hand|palm|thumb|f_)", j)) for j in joints])[dom]
keep &= ~schuh
if os.environ.get("OHNE_HAND", "1") == "1": keep &= ~hand
gruppen = {}
for j in np.unique(dom[keep]):
    gruppen.setdefault(joints[j], keep & (dom == j) & (kopf < 0.3))
gruppen["spine_006"] = keep & (kopf >= 0.3)                       # Kopf am Stück
for b in ("spine_004", "spine_005"):                                 # Hals überlappt in den Kopf
    if b in gruppen: gruppen[b] = gruppen[b] | (keep & (dom == ji[b]) & (kopf >= 0.3) & (kopf < 0.7))
KS = float(os.environ.get("KOPF_SMAX", "1.0")); KA = float(os.environ.get("KOPF_ASP", "3"))
for name, sel in gruppen.items():
    if sel.sum() < 20 or name not in K: continue
    s_ = sc[sel].copy()
    if name == "spine_006":
        s_ = np.minimum(s_, s_.min(1, keepdims=True) * KA); s_ = np.minimum(s_, KS)
    t = np.array(K[name][:3]); qv = K[name][3:7]
    p = qrot(qv, pos[sel] - t, inv=True)
    X = qrot(qv, Rue[sel][:, :, 0], inv=True); Y = qrot(qv, Rue[sel][:, :, 1], inv=True); Z = qrot(qv, Rue[sel][:, :, 2], inv=True)
    glb(os.path.join(ORD, "SMS_%s_%s.glb" % (ID, name)), p, X, Y, Z, s_, lin[sel], S['op'][sel])
    liste.append([name, int(sel.sum())])
'''
open("splat_knochen.py", "w", encoding="utf-8").write(s.replace(alt, neu))

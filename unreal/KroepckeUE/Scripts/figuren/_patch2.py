s = open("splat_knochen.py", encoding="utf-8").read()
alt = "loc = S['pos'] @ inv[:3, :3].T + inv[:3, 3]\n"
neu = alt + '''PUSH = float(os.environ.get("PUSH", "0.8")) / 100.0      # Splats mind. so weit vor die Hülle schieben (statt Hüllen-Einzug, der an Nähten reißt)
if PUSH > 0:
    from scipy.spatial import cKDTree
    H = np.load(I + "/b2_huelle.npz"); HV, HF = H['V'].astype(np.float64), H['F']
    fn = np.cross(HV[HF[:, 1]] - HV[HF[:, 0]], HV[HF[:, 2]] - HV[HF[:, 0]])
    vn = np.zeros_like(HV)
    for k in range(3): np.add.at(vn, HF[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    _, ii = cKDTree(HV).query(loc, k=8, workers=-1)
    nn = vn[ii].mean(1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    sd = ((loc - HV[ii].mean(1)) * nn).sum(1)
    weg = (sd < PUSH) & (sd > -0.03)
    loc[weg] += nn[weg] * (PUSH - sd[weg])[:, None]
    print("vorgeschoben", int(weg.sum()), "Median vorher mm", round(float(np.median(sd)) * 1000, 1))
'''
assert alt in s
open("splat_knochen.py", "w", encoding="utf-8").write(s.replace(alt, neu, 1))

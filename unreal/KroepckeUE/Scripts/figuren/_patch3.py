s = open("splat_knochen.py", encoding="utf-8").read()
alt = "joints = [j.replace(\".\", \"_\") for j in json.load(open(WA + ID + \"_skin.json\"))['joints']]\n"
assert alt in s
neu = alt + '''if os.environ.get("HUELLEN_GEWICHT", "1") == "1":       # Knochen wie die Hülle in UE (nächste Hüllen-Ecke), damit Splats exakt mit dem Mesh gehen
    from scipy.spatial import cKDTree
    G = np.load(I + "/c_gewichte.npz"); gn = [str(x).replace(".", "_") for x in G['gn']]
    _, jj = cKDTree(np.load(I + "/c_co.npy")).query(loc, k=1, workers=-1)
    dom_g = G['W'][jj].argmax(1)
    dom = np.array([joints.index(gn[k]) if gn[k] in joints else -1 for k in range(len(gn))])[dom_g]
    print("Hüllen-Gewichte genutzt, ohne Zuordnung", int((dom < 0).sum()))
    dom[dom < 0] = 0
'''
s = s.replace(alt, neu, 1)
# dom wird vorher aus skin.bin gesetzt -> Reihenfolge prüfen
open("splat_knochen.py", "w", encoding="utf-8").write(s)

s = open("splat_knochen.py", encoding="utf-8").read()
a = '    dom[dom < 0] = 0\n'
s = s.replace(a, a + '''    WG = np.zeros((n, len(joints)))
    for k, g in enumerate(gn):
        if g in joints: WG[:, joints.index(g)] = G['W'][jj, k]
''', 1)
b = "W /= np.maximum(W.sum(1, keepdims=True), 1e-6)\n"
assert b in s
s = s.replace(b, b + "if 'WG' in globals(): W = WG / np.maximum(WG.sum(1, keepdims=True), 1e-6)\n", 1)
open("splat_knochen.py", "w", encoding="utf-8").write(s)

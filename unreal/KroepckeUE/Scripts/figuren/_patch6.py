s = open("splat_knochen.py", encoding="utf-8").read()
a = 'kopf = W[:, ji["spine_005"]] + W[:, ji["spine_006"]]\n'
assert a in s
s = s.replace(a, a + '''GL = float(os.environ.get("GLIED_MIN", "0.2"))           # Glied vor Rumpf: sonst bleiben Ärmel/Hosen-Teile in der Ausgangspose
for kind, eltern in (("upper_arm_L", ("shoulder_L", "spine_003", "spine_002")), ("upper_arm_R", ("shoulder_R", "spine_003", "spine_002")),
                     ("thigh_L", ("spine", "spine_001")), ("thigh_R", ("spine", "spine_001"))):
    if kind in ji:
        um = np.isin(dom, [ji[e] for e in eltern if e in ji]) & (W[:, ji[kind]] >= GL)
        dom[um] = ji[kind]
''', 1)
open("splat_knochen.py", "w", encoding="utf-8").write(s)

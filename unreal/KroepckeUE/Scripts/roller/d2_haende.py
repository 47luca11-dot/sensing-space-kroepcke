# Misst je Figur die Handlage im Mesh (Mitte und halbe Dicke der Finger, Spitze) -> Import/Roller/haende.json. Laeuft im Blender mit PB (d_pose_bl).
import bpy, json
import numpy as np
W = r"C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/Roller/haende.json"
RP = PB['RP']; AUS = {}
for n in PB['ID']:
    F = PB['figur'](n); m = next(c for c in bpy.data.objects['ARM_' + n].children if c.type == 'MESH'); AUS[n] = {}
    for s in 'LR':
        h = F.hand[s]; W0 = F.P0['hand_' + s]; e = '.' + s
        fi = {g.index for g in m.vertex_groups if g.name.startswith('f_') and g.name.endswith(e)}; pa = {g.index for g in m.vertex_groups if g.name.startswith('palm') and g.name.endswith(e)}
        A, B = [], []
        for v in m.data.vertices:
            wf = sum(g.weight for g in v.groups if g.group in fi); wp = sum(g.weight for g in v.groups if g.group in pa)
            if wf + wp < .6: continue
            d = RP.sub((v.co.x * 100, -v.co.y * 100, v.co.z * 100), W0); A.append((RP.dot(d, h['fd']), RP.dot(d, h['kn']), RP.dot(d, h['n']), wf))
        A = np.array(A); tip = float(np.percentile(A[:, 0], 99.5)); z = A[(A[:, 0] > tip * .5) & (A[:, 0] < tip * .72)]
        # Mittelflaeche: je kn-Streifen Mitte zwischen Ober- und Unterseite
        mi, di = [], []
        for k in np.arange(z[:, 1].min() + .5, z[:, 1].max() - .5, .6):
            q = z[abs(z[:, 1] - k) < .5][:, 2]
            if len(q) > 6: lo, hi = np.percentile(q, [3, 97]); mi.append((lo + hi) / 2); di.append((hi - lo) / 2)
        AUS[n][s] = dict(fn=round(float(np.median(mi)), 2), ft=round(float(np.clip(np.median(di), .6, 1.5)), 2), tip=round(tip, 1), km=round(float(np.median(z[:, 1])), 2)); print(n, s, AUS[n][s], 'roh', round(float(np.median(di)), 2), len(z))
json.dump(AUS, open(W, 'w'), indent=1)

# Blender: natürliche Geschwindigkeit der Geh-/Lauf-Clips (Standfuß-Gleiten) + Clip-Längen -> tempo.json
import bpy, sys, os, json, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ID = argv[0], argv[1]
sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
res = {"fps": sc.render.fps / sc.render.fps_base, "clips": {}}
for act in bpy.data.actions:
    f0, f1 = [int(round(x)) for x in act.frame_range]
    res["clips"][act.name] = {"f0": f0, "f1": f1, "dauer": (f1 - f0) / res["fps"]}
for c in ("Walk", "Run", "Sneak"):
    act = bpy.data.actions.get("%s_%s" % (ID, c))
    if not act: continue
    arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
    f0, f1 = [int(round(x)) for x in act.frame_range]
    P = {s: [] for s in ("foot.L", "foot.R")}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for s in P:
            pb = arm.pose.bones[s]; P[s].append(np.array(arm.matrix_world @ pb.tail))
    v = []
    for s in P:
        p = np.array(P[s]); z = p[:, 2]
        stand = z < z.min() + 0.25 * (z.max() - z.min())
        dy = np.diff(p[:, 1]) * res["fps"]
        st = stand[:-1] & stand[1:]
        v += list(np.abs(dy[st]))
    res["clips"][act.name]["tempo"] = float(np.median(v))
    print(c, "Tempo %.2f m/s" % np.median(v), "Dauer %.2f s" % res["clips"][act.name]["dauer"])
json.dump(res, open(os.path.join(OUT, "tempo.json"), "w"), indent=1)

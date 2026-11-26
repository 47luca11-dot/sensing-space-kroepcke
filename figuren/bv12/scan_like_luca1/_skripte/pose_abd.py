# wie pose_multi.py, aber Oberarme zusätzlich um ABD Grad nach außen (Welt-Drehung um die Vor-Rück-Achse am Schultergelenk)
import bpy, sys, json, os, math, numpy as np
from mathutils import Matrix
argv = sys.argv[sys.argv.index("--") + 1:]
ID, SKIN, OUT, ABD = argv[0], argv[1], argv[2], float(argv[3]); JOBS = argv[4:]
rig = bpy.data.objects[ID + "_rig"]; sc = bpy.context.scene
joints = json.load(open(SKIN))["joints"]; rig.animation_data_create(); M = rig.matrix_world
for job in JOBS:
    act_n, frs = job.split(":")
    for i, fr in enumerate(frs.split(",")):
        fr = float(fr)
        if act_n == "rest":
            rig.animation_data.action = None
            for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        else:
            act = bpy.data.actions[ID + "_" + act_n]; rig.animation_data.action = act
            if act.slots: rig.animation_data.action_slot = act.slots[0]
            f0, f1 = act.frame_range; sc.frame_set(int(round(f0 + (f1 - f0) * fr)))
        bpy.context.view_layer.update()
        for s, sg in (("L", -1), ("R", 1)):
            pb = rig.pose.bones["upper_arm." + s]; h = pb.head.copy()
            pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(sg * ABD), 4, 'Y') @ Matrix.Translation(-h) @ pb.matrix
            bpy.context.view_layer.update()
        mats = np.stack([np.array(M @ rig.pose.bones[j].matrix @ rig.data.bones[j].matrix_local.inverted() @ M.inverted()) for j in joints])
        np.savez(os.path.join(OUT, f"{act_n}_{i}_abd{int(ABD)}.npz"), mats=mats)
        if act_n != "rest":
            for pb in rig.pose.bones: pass
print("POSEN fertig")

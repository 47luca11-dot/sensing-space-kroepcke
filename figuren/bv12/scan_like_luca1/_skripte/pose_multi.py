# headless: Deformationsmatrizen für mehrere Aktionen/Bilder -> <out>/<akt>_<i>.npz
import bpy, sys, json, os, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
ID, SKIN, OUT = argv[0], argv[1], argv[2]; JOBS = argv[3:]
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
        mats = np.stack([np.array(M @ rig.pose.bones[j].matrix @ rig.data.bones[j].matrix_local.inverted() @ M.inverted()) for j in joints])
        np.savez(os.path.join(OUT, f"{act_n}_{i}.npz"), mats=mats)
print("POSEN fertig")

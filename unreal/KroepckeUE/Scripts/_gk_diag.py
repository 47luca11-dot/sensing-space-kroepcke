import unreal
AL = unreal.AnimationLibrary
a = unreal.load_asset("/Game/Figuren/Luca1/Clips/A_Luca1_Walk")
skm = unreal.load_asset("/Game/Figuren/Luca1/SK_Luca1")
for b in ("upper_arm_l", "forearm_l", "f_index_01_l", "thigh_l"):
    for f in (0, 13):
        pose = AL.get_bone_pose_for_frame(a, b, f, False)
        print(b, f, pose.rotation.rotator(), pose.translation)
    try:
        r = skm.get_ref_pose_transform(b) if hasattr(skm, "get_ref_pose_transform") else None
    except Exception as e: r = e
    print("  ref", r.rotation.rotator() if hasattr(r, "rotation") else r)
print([m for m in dir(skm) if "ref" in m.lower()][:10])

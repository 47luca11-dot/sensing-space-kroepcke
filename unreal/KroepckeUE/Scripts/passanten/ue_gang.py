"""Geh- und Stehbewegung unserer Figuren auf das einfache Menschen-Skelett uebertragen (IK Retargeter, Mini-Projekt): /Game/Prolog/Menge/P_*"""
import unreal, traceback
Z = "/Game/Prolog/Menge"; Q = "/Game/Figuren/Luca1"; eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
def neu(n, c, f):
    if eal.does_asset_exist(Z + "/" + n): eal.delete_asset(Z + "/" + n)
    return at.create_asset(n, Z, c, f)
def rig(n, mesh, wurzel, K):
    r = neu(n, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory()); c = unreal.IKRigController.get_controller(r); print(n, "Mesh", c.set_skeletal_mesh(mesh), "Wurzel", c.set_retarget_root(wurzel))
    for k, (a, b) in K.items(): print("  ", k, c.add_retarget_chain(k, a, b, ""))
    return r
A = eal.load_asset(Q + "/SK_Luca1"); B = eal.load_asset(Z + "/SKM_Manny_Simple")
KA = {"Spine": ("spine_001", "spine_003"), "Neck": ("spine_004", "spine_005"), "Head": ("spine_006", "spine_006")}; KB = {"Spine": ("spine_01", "spine_05"), "Neck": ("neck_01", "neck_02"), "Head": ("head", "head")}
for S, s in (("L", "l"), ("R", "r")):
    KA.update({"Clav" + S: ("shoulder_" + S, "shoulder_" + S), "Arm" + S: ("upper_arm_" + S, "hand_" + S), "Leg" + S: ("thigh_" + S, "toe_" + S)}); KB.update({"Clav" + S: ("clavicle_" + s, "clavicle_" + s), "Arm" + S: ("upperarm_" + s, "hand_" + s), "Leg" + S: ("thigh_" + s, "ball_" + s)})
    for f in ("index", "middle", "ring", "pinky", "thumb"): v = "" if f == "thumb" else "f_"; KA[f + S] = (v + f + "_01_" + S, v + f + "_03_" + S); KB[f + S] = (f + "_01_" + s, f + "_03_" + s)
try:
    ra, rb = rig("IK_Figur", A, "spine", KA), rig("IK_Einfach", B, "pelvis", KB)
    rt = neu("RTG_Gang", unreal.IKRetargeter, unreal.IKRetargetFactory()); c = unreal.IKRetargeterController.get_controller(rt); SO = unreal.RetargetSourceOrTarget
    print([x for x in dir(c) if not x.startswith("_")][:80])
    c.set_ik_rig(SO.SOURCE, ra); c.set_ik_rig(SO.TARGET, rb); c.set_preview_mesh(SO.SOURCE, A); c.set_preview_mesh(SO.TARGET, B)
    for n in ("add_default_ops",):
        if hasattr(c, n): print(n, getattr(c, n)())
    for w, r in ((SO.SOURCE, ra), (SO.TARGET, rb)):
        if hasattr(c, "assign_ik_rig_to_all_ops"): c.assign_ik_rig_to_all_ops(w, r)
    c.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
    for op in range(c.get_num_retarget_ops() if hasattr(c, "get_num_retarget_ops") else 0): print("  Op", op, c.get_op_name(op), c.get_retarget_op_enabled(op) if hasattr(c, "get_retarget_op_enabled") else "")
    c.auto_align_all_bones(SO.TARGET); eal.save_loaded_asset(rt, False)
    L = [unreal.AssetRegistryHelpers.get_asset_registry().get_asset_by_object_path(p + "." + p.split("/")[-1]) for p in (Q + "/Clips/A_Luca1_Walk", Q + "/Clips/A_Luca1_Idle_Breathing", Q + "/BS_Luca1_Fortbewegung")]
    R = unreal.IKRetargetBatchOperation.duplicate_and_retarget(L, A, B, rt, "", "", "P_", "", False, True) if False else unreal.IKRetargetBatchOperation.duplicate_and_retarget(L, A, B, rt, search="", replace="", prefix="P_", suffix="")
    for x in R: print("ERGEBNIS", x.package_name, x.asset_class_path.asset_name)
    for x in R:
        p = str(x.package_name); z = Z + "/" + p.split("/")[-1]
        if p != z:
            if eal.does_asset_exist(z): eal.delete_asset(z)
            print("nach", z, eal.rename_asset(p, z))
        eal.save_asset(z, False)
    print("GANG fertig")
except Exception: print(traceback.format_exc())

# Mos Mech (figuren/mech, Commit a71a1048) als fünfte Figur ins Unreal-Projekt:
# SK_Mech auf dem LUCA-1-Skelett (gleiche 61 Knochen -> alle Luca1-Clips/ABP passen), 8 PBR-Materialien (M_Mech + MI_Mech_<Slot>,
# Leucht-Parameter für die Spiel-Mechaniken), Clips A_Mech_* (Import/Figuren/mech/clips_einzeln, aus bl_mech_ue.py), ABP_Mech (Kopie ABP_Luca1).
import unreal, os, glob
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(PROJ, "Import", "Figuren", "mech")
D = "/Game/Figuren/Mech"
SKEL = eal.load_asset("/Game/Figuren/Luca1/SK_Luca1_Skeleton")
# Blender-Werte (mech.blend): Grundfarbe, Metallic, Rauheit, Leuchtfarbe, Leuchtkraft
MATS = {
    "Mech_Rahmen":     ((0.045, 0.048, 0.055), 0.85, 0.38, (0, 0, 0), 0.0),
    "Mech_Panzer":     ((0.62, 0.64, 0.63), 0.35, 0.42, (0, 0, 0), 0.0),
    "Mech_Akzent":     ((0.95, 0.33, 0.04), 0.2, 0.45, (0, 0, 0), 0.0),
    "Mech_Leuchten":   ((0.15, 0.85, 1.0), 0.0, 0.3, (0.15, 0.85, 1.0), 6.0),
    "Mech_Duesenglut": ((1.0, 0.45, 0.1), 0.0, 0.3, (1.0, 0.45, 0.12), 8.0),
    "Mech_Visier":     ((0.01, 0.015, 0.02), 0.6, 0.08, (0, 0, 0), 0.0),
    "Mech_Auge":       ((0.15, 0.85, 1.0), 0.0, 0.3, (0.15, 0.85, 1.0), 12.0),
    "Mech_Greifer":    ((0.08, 0.085, 0.09), 0.9, 0.3, (0, 0, 0), 0.0),
}
if not eal.does_directory_exist(D): eal.make_directory(D)
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
try:
    # ---- Mesh ----
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("import_animations", False); ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False); ui.set_editor_property("create_physics_asset", False)
    ui.set_editor_property("skeleton", SKEL)
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    sd.set_editor_property("import_morph_targets", False); sd.set_editor_property("convert_scene", True)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(SRC, "SK_Mech.fbx")); t.set_editor_property("destination_path", D)
    t.set_editor_property("destination_name", "SK_Mech")
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    print("Mesh:", list(t.get_editor_property("imported_object_paths")))

    # ---- Clips ----
    tasks = []
    for f in sorted(glob.glob(os.path.join(SRC, "clips_einzeln", "A_Mech_*.fbx"))):
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", False); ui.set_editor_property("import_as_skeletal", True); ui.set_editor_property("automated_import_should_detect_type", False)
        ui.set_editor_property("original_import_type", unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property("import_animations", True); ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
        ui.set_editor_property("skeleton", SKEL)
        ad = ui.get_editor_property("anim_sequence_import_data")
        ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        ad.set_editor_property("remove_redundant_keys", False); ad.set_editor_property("convert_scene", True)
        for k, v in (("do_not_import_curve_with_zero", True), ("import_custom_attribute", False), ("import_bone_tracks", True)):
            try: ad.set_editor_property(k, v)
            except Exception: pass
        tk = unreal.AssetImportTask(); tk.set_editor_property("filename", f); tk.set_editor_property("destination_path", D + "/Clips")
        tk.set_editor_property("destination_name", os.path.splitext(os.path.basename(f))[0])
        tk.set_editor_property("automated", True); tk.set_editor_property("save", True); tk.set_editor_property("replace_existing", True)
        tk.set_editor_property("options", ui); tasks.append(tk)
    at.import_asset_tasks(tasks)
    ok = [str(x).split("/")[-1].split(".")[0] for tk in tasks for x in tk.get_editor_property("imported_object_paths")]
    print("Clips", len(ok), "von", len(tasks))
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")

# ---- Material M_Mech (Parameter) ----
mp = D + "/M_Mech"
if eal.does_asset_exist(mp):
    m = eal.load_asset(mp)
else:
    m = at.create_asset("M_Mech", D, unreal.Material, unreal.MaterialFactoryNew())
    P = unreal.MaterialProperty
    farbe = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, -200); farbe.set_editor_property("parameter_name", "Farbe")
    met = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 0); met.set_editor_property("parameter_name", "Metallic")
    rau = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 100); rau.set_editor_property("parameter_name", "Rauheit")
    glut = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 250); glut.set_editor_property("parameter_name", "Glutfarbe")
    kraft = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 420); kraft.set_editor_property("parameter_name", "Leuchtkraft")
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 300)
    MEL.connect_material_property(farbe, "", P.MP_BASE_COLOR)
    MEL.connect_material_property(met, "", P.MP_METALLIC)
    MEL.connect_material_property(rau, "", P.MP_ROUGHNESS)
    MEL.connect_material_expressions(glut, "", mul, "A"); MEL.connect_material_expressions(kraft, "", mul, "B")
    MEL.connect_material_property(mul, "", P.MP_EMISSIVE_COLOR)
    m.set_editor_property("used_with_skeletal_mesh", True)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
mis = {}
for name, (c, me, r, g, k) in MATS.items():
    p = D + "/MI_" + name
    mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_" + name, D, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, m)
    MEL.set_material_instance_vector_parameter_value(mi, "Farbe", unreal.LinearColor(c[0], c[1], c[2], 1))
    MEL.set_material_instance_scalar_parameter_value(mi, "Metallic", me)
    MEL.set_material_instance_scalar_parameter_value(mi, "Rauheit", r)
    MEL.set_material_instance_vector_parameter_value(mi, "Glutfarbe", unreal.LinearColor(g[0], g[1], g[2], 1))
    MEL.set_material_instance_scalar_parameter_value(mi, "Leuchtkraft", k)
    eal.save_loaded_asset(mi); mis[name] = mi

skm = eal.load_asset(D + "/SK_Mech")
neu = []
for sm in skm.get_editor_property("materials"):
    sn = str(sm.get_editor_property("material_slot_name"))
    mi = mis.get(sn) or next((v for k, v in mis.items() if sn.startswith(k)), mis["Mech_Panzer"])
    neu.append(unreal.SkeletalMaterial(material_interface=mi, material_slot_name=sm.get_editor_property("material_slot_name")))
skm.set_editor_property("materials", neu)
pa = eal.load_asset("/Game/Figuren/Luca1/SK_Luca1_PhysicsAsset")
if pa: skm.set_editor_property("physics_asset", pa)
eal.save_loaded_asset(skm)
print("Slots", [(str(s.get_editor_property("material_slot_name")), s.get_editor_property("material_interface").get_name()) for s in skm.get_editor_property("materials")])
print("Skelett", skm.get_editor_property("skeleton").get_name(), "Grenzen", skm.get_bounds().box_extent)

# ---- AnimBP: Kopie von ABP_Luca1 (gleiches Skelett) ----
if not eal.does_asset_exist(D + "/ABP_Mech"):
    eal.duplicate_asset("/Game/Figuren/Luca1/ABP_Luca1", D + "/ABP_Mech")
abp = eal.load_asset(D + "/ABP_Mech"); eal.save_loaded_asset(abp)
print("ABP", abp.get_name(), unreal.BlueprintEditorLibrary.generated_class(abp))
print("Clips im Ordner", sorted(x.split(".")[-1] for x in eal.list_assets(D + "/Clips", recursive=False, include_folder=False)))

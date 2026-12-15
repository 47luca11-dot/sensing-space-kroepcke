FID='bv9'; NAME='Luca1'
# Erwartet FID, NAME: gespeicherte Import-Optionen des SK auf Morph Targets + Referenzpose stellen und neu importieren
def _gm(FID, NAME):
    import unreal, os
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    d = "/Game/Figuren/" + NAME; skm = eal.load_asset(d + "/SK_" + NAME)
    aid = skm.get_editor_property("asset_import_data")
    for k, v in (("import_morph_targets", True), ("update_skeleton_reference_pose", True), ("import_meshes_in_bone_hierarchy", True)):
        try: aid.set_editor_property(k, v)
        except Exception as e: print("opt", k, e)
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("import_animations", False); ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False); ui.set_editor_property("skeleton", eal.load_asset(d + "/SK_%s_Skeleton" % NAME))
    ui.set_editor_property("skeletal_mesh_import_data", aid)
    t = unreal.AssetImportTask(); t.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\%s\SK_%s.fbx" % (FID, NAME))
    t.set_editor_property("destination_path", d); t.set_editor_property("destination_name", "SK_" + NAME)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True); t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
    skm = eal.load_asset(d + "/SK_" + NAME)
    mi = eal.load_asset(d + "/MI_" + NAME); mh = eal.load_asset(d + "/MI_%s_Haende" % NAME) if eal.does_asset_exist(d + "/MI_%s_Haende" % NAME) else mi
    skm.set_editor_property("materials", [unreal.SkeletalMaterial(material_interface=(mh if "Haende" in str(s.get_editor_property("material_slot_name")) else mi),
                                          material_slot_name=s.get_editor_property("material_slot_name")) for s in skm.get_editor_property("materials")])
    eal.save_loaded_asset(skm)
    print(NAME, "Morphs", [m.get_name() for m in skm.get_editor_property("morph_targets")], "Slots", len(skm.get_editor_property("materials")))
_gm(FID, NAME)

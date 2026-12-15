# Erwartet NAME, FID: SKG_<NAME>.fbx (Import/Splat/gs) als Skeletal Mesh mit dem Skelett der Figur importieren, Material M_GS
def _gi(NAME, FID):
    import unreal, os
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("import_animations", False); ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False); ui.set_editor_property("create_physics_asset", False)
    ui.set_editor_property("skeleton", eal.load_asset("/Game/Figuren/%s/SK_%s_Skeleton" % ((globals().get("SKEL", NAME),) * 2)))
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    sd.set_editor_property("import_morph_targets", True); sd.set_editor_property("convert_scene", True)
    sd.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    sd.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    for k_, v_ in (("keep_overlapping_vertices", True), ("threshold_position", 0.0), ("threshold_tangent_normal", 0.0), ("threshold_uv", 0.0)):
        try: sd.set_editor_property(k_, v_)
        except Exception as e_: print("hinweis", k_)
    _p = "/Game/Figuren/_Splat/GS/SKG_" + NAME
    if eal.does_asset_exist(_p):            # Reimport nimmt die gespeicherten Optionen -> dort setzen
        aid = eal.load_asset(_p).get_editor_property("asset_import_data")
        for k_, v_ in (("import_morph_targets", True), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
                       ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE), ("convert_scene", True)):
            try: aid.set_editor_property(k_, v_)
            except Exception as e_: print("hinweis", k_)
        ui.set_editor_property("skeletal_mesh_import_data", aid)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Splat\gs\SKG_%s.fbx" % NAME)
    t.set_editor_property("destination_path", "/Game/Figuren/_Splat/GS"); t.set_editor_property("destination_name", "SKG_" + NAME)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")
    skm = eal.load_asset("/Game/Figuren/_Splat/GS/SKG_" + NAME)
    m = eal.load_asset(globals().get("MAT", "/Game/Figuren/_Splat/GS/M_GS"))
    skm.set_editor_property("materials", [unreal.SkeletalMaterial(material_interface=m, material_slot_name="M_GS")])
    eal.save_loaded_asset(skm)
    print("GS-Import", NAME, "Morphs", [m.get_name() for m in skm.get_editor_property("morph_targets")], list(t.get_editor_property("imported_object_paths")), skm.get_bounds())
_gi(NAME, FID)

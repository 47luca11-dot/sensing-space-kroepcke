import unreal
MEL = unreal.MaterialEditingLibrary
for p in ("/LidarPointCloud/Materials/M_LidarPointCloud", "/LidarPointCloud/Materials/M_LidarPointCloud_Masked"):
    m = unreal.EditorAssetLibrary.load_asset(p)
    if not m: print("fehlt", p); continue
    print(p, m.get_editor_property("blend_mode"), m.get_editor_property("shading_model"), m.get_editor_property("used_with_lidar_point_cloud") if hasattr(m, "used_with_lidar_point_cloud") else "")
    for e in MEL.get_material_expressions(m):
        nm = e.get_class().get_name(); extra = ""
        try: extra = str(e.get_editor_property("parameter_name"))
        except Exception: pass
        print("   ", nm, extra)
    for pr in (unreal.MaterialProperty.MP_BASE_COLOR, unreal.MaterialProperty.MP_EMISSIVE_COLOR, unreal.MaterialProperty.MP_OPACITY_MASK, unreal.MaterialProperty.MP_OPACITY):
        print("   ", pr, MEL.get_material_property_input_node(m, pr))

import unreal
mel = unreal.MaterialEditingLibrary
m = unreal.EditorAssetLibrary.load_asset("/Game/Kroepcke/PBR/M_KroepckePBR")
cu = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
code = cu.get_editor_property("code")
alt = "float3 n = normalize(Nw);"
neu = ("float3 nv = normalize(Nw);\n"
       "float3 gn = normalize(cross(ddy(Pw), ddx(Pw)));\n"
       "if (dot(gn, Parameters.CameraVector) < 0) gn = -gn;\n"
       "float3 n = (dot(nv, gn) < 0.6) ? gn : nv;")
if alt in code:
    cu.set_editor_property("code", code.replace(alt, neu, 1))
    mel.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m)
    print("Normalen-Korrektur eingebaut")
else:
    print("schon eingebaut" if "gn = normalize" in code else "Muster nicht gefunden")

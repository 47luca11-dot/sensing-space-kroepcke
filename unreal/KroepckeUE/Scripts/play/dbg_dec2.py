import unreal
MEL=unreal.MaterialEditingLibrary
for n in ("M_Decal_Naesse","M_Decal_Pfuetzen"):
    m=unreal.load_asset("/Game/Spiel/Material/"+n)
    try: print(n,m.get_editor_property("blend_mode"),m.get_editor_property("material_domain"))
    except Exception as e: print(e)
    try:
        s=MEL.get_statistics(m); print("Anweisungen PS", s.num_pixel_shader_instructions, "Texturen", s.num_pixel_texture_samples)
    except Exception as e: print("stat",e)
    for p in ("MP_BASE_COLOR","MP_ROUGHNESS","MP_OPACITY","MP_NORMAL"):
        e=MEL.get_material_property_input_node(m,getattr(unreal.MaterialProperty,p)); print(" ",p, e.get_name() if e else None)

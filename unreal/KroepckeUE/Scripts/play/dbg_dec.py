def _d():
    import unreal
    m = unreal.load_asset("/Game/Spiel/Material/M_Decal_Naesse")
    print([p for p in dir(m) if "decal" in p.lower()])
    for n in ("M_Decal_Naesse", "M_Decal_Pfuetzen"):
        mm = unreal.load_asset("/Game/Spiel/Material/" + n)
        print(n, unreal.MaterialEditingLibrary.get_statistics(mm).num_pixel_shader_instructions if hasattr(unreal.MaterialEditingLibrary, "get_statistics") else "")
    for p in ("/Game/UI/Start/M_PP_Kulisse", "/Game/UI/Material/M_PP_Wetter"):
        mm = unreal.load_asset(p); st = unreal.MaterialEditingLibrary.get_statistics(mm)
        print(p, st.num_pixel_shader_instructions)
_d()

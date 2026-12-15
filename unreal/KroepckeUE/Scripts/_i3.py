import unreal
eal=unreal.EditorAssetLibrary
for p in eal.list_assets("/Game/Kroepcke/Korrekturen/kroepcke_center_pc",recursive=True,include_folder=False):
    m=eal.load_asset(p)
    if isinstance(m,unreal.StaticMesh):
        print(p, [ (str(s.material_slot_name), s.material_interface.get_name() if s.material_interface else None) for s in m.static_materials][:40])
mi=eal.load_asset("/Game/Kroepcke/Korrekturen/kroepcke_center_pc/kroepcke_center_pc/Materials/MI_PBR_KC_Limestone_501")
for x in mi.texture_parameter_values: print(x.parameter_info.name, x.parameter_value.get_path_name() if x.parameter_value else None)
for x in mi.vector_parameter_values: print(x.parameter_info.name, x.parameter_value)

import unreal
eal=unreal.EditorAssetLibrary
for p in eal.list_assets("/Game/Kroepcke/Kachel_k_172_-172/w0",recursive=True,include_folder=False):
    m=eal.load_asset(p)
    if isinstance(m,unreal.StaticMesh):
        print([(str(s.material_slot_name), s.material_interface.get_name()) for s in m.static_materials if s.material_interface and "GLAS" in s.material_interface.get_name()])

import unreal
eal=unreal.EditorAssetLibrary
for part in ("w3","b1"):
    for p in eal.list_assets("/Game/Kroepcke/Kachel_kroepcke/"+part,recursive=True,include_folder=False):
        m=eal.load_asset(p)
        if isinstance(m,unreal.StaticMesh):
            print(part,[(str(s.material_slot_name), s.material_interface.get_name() if s.material_interface else None) for s in m.static_materials])

import unreal
eal = unreal.EditorAssetLibrary
m = eal.load_asset("/Game/Kroepcke/Kachel_kroepcke/b1/kroepcke_nah_b1/StaticMeshes/kroepcke_nah_b1")
sm = m.static_materials
print(len(sm), [(str(s.material_slot_name), s.material_interface.get_path_name() if s.material_interface else None) for s in sm[:4]])
print("MI_PBR vorhanden:", len([p for p in eal.list_assets("/Game/Kroepcke/Kachel_kroepcke/b1", recursive=True, include_folder=False) if "MI_PBR_" in p]))
print("Materials-Ordner:", len(eal.list_assets("/Game/Kroepcke/Kachel_kroepcke/b1/kroepcke_nah_b1/Materials", recursive=False, include_folder=False)))

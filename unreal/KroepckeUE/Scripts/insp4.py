import unreal
eal = unreal.EditorAssetLibrary
for p in ["/Game/Kroepcke/Kachel_kroepcke/p0/kroepcke_nah_p0/StaticMeshes/kroepcke_nah_p0", "/Game/Kroepcke/Unterlage/kroepcke/kroepcke_nah_pu/StaticMeshes/kroepcke_nah_pu"]:
    m = eal.load_asset(p)
    print(p.split("/")[-1], [(str(s.material_slot_name), s.material_interface.get_path_name() if s.material_interface else None) for s in m.static_materials] if m else "fehlt")

import unreal
eal = unreal.EditorAssetLibrary
for part in ["p0", "b0", "b1"]:
    m = eal.load_asset("/Game/Kroepcke/Kachel_kroepcke/%s/kroepcke_nah_%s/StaticMeshes/kroepcke_nah_%s" % (part, part, part))
    print(part, [(str(s.material_slot_name), s.material_interface.get_name()) for s in m.static_materials])

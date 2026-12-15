import unreal
pc = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/PC_Kroepcke")
pts = pc.get_points_in_box_as_copies(unreal.Vector(0, 1000, 300), unreal.Vector(500, 500, 400), True, True)
print(len(pts)); print([ (p.color, ) for p in pts[:3]])

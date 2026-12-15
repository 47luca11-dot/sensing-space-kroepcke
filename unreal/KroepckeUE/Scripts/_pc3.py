import unreal
pc = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/PC_Kroepcke")
for nm, cy in (("Nord (Y<0)", -11000), ("Süd (Y>0)", 11000)):
    pts = pc.get_points_in_box_as_copies(unreal.Vector(1500, cy, -700), unreal.Vector(4500, 9000, 300), True, True)
    print(nm, "Punkte unter -4 m:", len(pts))

import unreal
pc = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/PC_Kroepcke")
w = unreal.EditorLevelLibrary.get_editor_world()
for x, y in ((2500, -8000), (2500, 8000), (-6000, 3000), (-6000, -3000), (8000, 2000)):
    h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, 6000), unreal.Vector(x, y, -3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    gz = h.to_tuple()[4].z if h and h.to_tuple()[0] else None
    pts = pc.get_points_in_box_as_copies(unreal.Vector(x, y, 2000), unreal.Vector(150, 150, 4000), True, True)
    zs = sorted(p.location.z for p in pts) if pts else []
    pz = zs[len(zs)//10] if zs else None
    pts2 = pc.get_points_in_box_as_copies(unreal.Vector(x, -y, 2000), unreal.Vector(150, 150, 4000), True, True)
    zs2 = sorted(p.location.z for p in pts2) if pts2 else []
    print("x%d y%d Mesh-Boden %s | Punkte unten %s | gespiegelt %s" % (x, y, gz, pz, zs2[len(zs2)//10] if zs2 else None))

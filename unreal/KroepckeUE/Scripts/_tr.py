import unreal
ell = unreal.EditorLevelLibrary; w = ell.get_editor_world()
cam = next(a for a in ell.get_all_level_actors() if a.get_actor_label() == "Kamera_kroepcke_n")
cl = cam.get_actor_location(); fw = cam.get_actor_forward_vector()
p = unreal.Vector(cl.x + fw.x * 900, cl.y + fw.y * 900, cl.z + 500)
hit = unreal.SystemLibrary.line_trace_single(w, p, unreal.Vector(p.x, p.y, p.z - 3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
t = hit.to_tuple(); print(cl, [ (i, v) for i, v in enumerate(t) if isinstance(v, (unreal.Vector, bool, float))][:8], t[9] if len(t)>9 else None)

import unreal
w = unreal.EditorLevelLibrary.get_editor_world()
for (x, y) in [(500, 2000), (-1500, -2500), (2000, -4600)]:
    hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, 3000), unreal.Vector(x, y, -3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    objs = [v for v in t if isinstance(v, (unreal.Actor, unreal.PrimitiveComponent))]
    a = next((v for v in objs if isinstance(v, unreal.Actor)), None)
    c = next((v for v in objs if isinstance(v, unreal.PrimitiveComponent)), None)
    z = next((v for v in t if isinstance(v, unreal.Vector)), None)
    print((x, y), round(z.z) if z else None, a.get_actor_label() if a else None, [m.get_name() for m in c.get_materials()][:2] if c else None, c.static_mesh.get_name() if c and hasattr(c, "static_mesh") else None)

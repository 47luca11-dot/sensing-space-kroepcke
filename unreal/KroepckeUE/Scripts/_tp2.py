TPZ = (40, 262, 150)
def _tp(x, z, yaw):
    import unreal, sys
    S = sys.modules["spiel.kern"].S; w = S["welt"]; p = S["pawn"]; p.set_actor_location(unreal.Vector(x * 100, z * 100, 30000), False, True)
    h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x * 100, z * 100, 25000), unreal.Vector(x * 100, z * 100, -3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [p], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None; y = t[4].z if t else 300
    p.set_actor_location(unreal.Vector(x * 100, z * 100, y + 110), False, True); S["yaw"] = yaw
    print("TP", x, z, "Boden", round(y), t[9].get_actor_label() if t and t[9] else None)
_tp(*TPZ)

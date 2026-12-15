import unreal, math
ell=unreal.EditorLevelLibrary; w=ell.get_editor_world()
cam=next(a for a in ell.get_all_level_actors() if a.get_actor_label()=="Kamera_sv_bahnhof")
p=cam.get_actor_location(); r=cam.get_actor_rotation()
for yaw_off,pitch in ((15,12),(20,20),(25,8),(30,15)):
    y=math.radians(r.yaw+yaw_off); pt=math.radians(pitch)
    d=unreal.Vector(math.cos(y)*math.cos(pt)*8000, math.sin(y)*math.cos(pt)*8000, math.sin(pt)*8000)
    hits=unreal.SystemLibrary.line_trace_multi(w,p,p+d,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],unreal.DrawDebugTrace.NONE,True) or []
    print(yaw_off,pitch,[(h.to_tuple()[9].get_actor_label() if h.to_tuple()[9] else None, round(h.to_tuple()[3]/100,1)) for h in hits[:3]])

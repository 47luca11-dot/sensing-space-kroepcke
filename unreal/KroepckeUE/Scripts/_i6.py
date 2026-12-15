import unreal, math
ell=unreal.EditorLevelLibrary; w=ell.get_editor_world()
trees=[a for a in ell.get_all_level_actors() if str(a.get_folder_path())=="Baeume"]
t=min(trees,key=lambda a:(a.get_actor_location().x+13550)**2+(a.get_actor_location().y+4750)**2)
L=t.get_actor_location(); print("Baum",t.get_actor_label(),L)
for dx,dy in [(0,0),(60,0),(-60,0),(0,60),(0,-60),(110,0),(-110,0),(0,110),(0,-110),(200,0)]:
    s=unreal.Vector(L.x+dx,L.y+dy,L.z+300); e=unreal.Vector(L.x+dx,L.y+dy,L.z-500)
    hits=unreal.SystemLibrary.line_trace_multi(w,s,e,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[t],unreal.DrawDebugTrace.NONE,True)
    r=[]
    for h in (hits or [])[:4]:
        tup=h.to_tuple(); r.append((round(tup[4].z-L.z), tup[9].get_actor_label() if tup[9] else None, [round(v,2) for v in (tup[6].x,tup[6].y,tup[6].z)], str(tup[11]) ))
    print(dx,dy,r)

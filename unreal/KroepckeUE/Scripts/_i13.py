import unreal, math, collections
ell=unreal.EditorLevelLibrary; w=ell.get_editor_world()
cx,cz=131.5,-37.3; hd=math.radians(200)
c=collections.Counter()
for d in range(8,40,2):
    for o in (-3,0,3,6):
        x=cx+math.sin(hd)*d+math.cos(hd)*o; z=cz-math.cos(hd)*d+math.sin(hd)*o
        s=unreal.Vector(x*100,z*100,500); e=unreal.Vector(x*100,z*100,-800)
        hs=unreal.SystemLibrary.line_trace_multi(w,s,e,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],unreal.DrawDebugTrace.NONE,True) or []
        names=[h.to_tuple()[9].get_actor_label() for h in hs if h.to_tuple()[9]][:3]
        c[tuple(names)]+=1
for k,v in c.most_common(): print(v,k)

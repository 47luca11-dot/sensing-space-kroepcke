import unreal
w=unreal.EditorLevelLibrary.get_editor_world()
pts=[]
for i in range(-12,13):
    for j in range(-12,13):
        x=-61.4+i*0.6; z=140.1+j*0.6
        hs=unreal.SystemLibrary.line_trace_multi(w,unreal.Vector(x*100,z*100,800),unreal.Vector(x*100,z*100,-800),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],unreal.DrawDebugTrace.NONE,True) or []
        if hs: pts.append((x,z,hs[0].to_tuple()[4].z/100, hs[0].to_tuple()[9].get_actor_label()))
import statistics
g=statistics.median(p[2] for p in pts)
hoch=[p for p in pts if p[2]>g+0.25 and p[2]<g+2.0]
print("Boden",round(g,2),"erhoeht",len(hoch))
if hoch:
    xs=[p[0] for p in hoch]; zs=[p[1] for p in hoch]; print("x",round(min(xs),1),round(max(xs),1),"z",round(min(zs),1),round(max(zs),1),"h",round(max(p[2] for p in hoch)-g,2), set(p[3] for p in hoch))

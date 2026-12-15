import csv,glob,os,sys,statistics as s
p=max(glob.glob("../Saved/Profiling/CSV/*.csv"),key=os.path.getmtime); alter=__import__("time").time()-os.path.getmtime(p)
if alter>25: print(sys.argv[1],"| KEINE MESSUNG, letzte CSV ist %d s alt"%alter); sys.exit(1)
R=list(csv.reader(open(p,encoding="utf-8",errors="replace")))
k=next(r for r in R if "FrameTime" in r); D=[]
for r in R[R.index(k)+1:]:
    if len(r)>=len(k)-2 and not r[0].startswith("["): D.append(r)
def m(n):
    if n not in k: return None
    i=k.index(n); v=[]
    for r in D[2:]:
        try: v.append(float(r[i]))
        except Exception: pass
    return round(s.median(v),1) if v else None
f=m("FrameTime"); print(sys.argv[1],"|",sys.argv[2][:90],"|",len(D),"Bilder | fps",round(1000/f,1) if f else None,"| ms frame",f,"game",m("GameThreadTime"),"render",m("RenderThreadTime"),"rhi",m("RHIThreadTime"),"gpu",m("GPUTime"))

i=k.index("GPUTime"); v=sorted(float(r[i]) for r in D[2:] if r[i].replace(".","").isdigit()); print("   GPU min/10%/90%/max", v[0], v[len(v)//10], v[9*len(v)//10], v[-1]) if v else 0

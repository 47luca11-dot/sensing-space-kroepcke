# liest die neueste CSV-Aufnahme: Mittelwerte/Median und die teuersten GPU-Durchgaenge. Aufruf: python lies.py <name> [topN]
import csv, glob, os, sys, statistics as s, time
P = "C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Saved/Profiling/CSV/*.csv"
p = max(glob.glob(P), key=os.path.getmtime); alter = time.time() - os.path.getmtime(p)
if alter > 40: print(sys.argv[1], "| KEINE MESSUNG, CSV %d s alt" % alter); sys.exit(1)
R = list(csv.reader(open(p, encoding="utf-8", errors="replace")))
k = next(r for r in R if "FrameTime" in r); D = [r for r in R[R.index(k) + 1:] if len(r) >= len(k) - 2 and not r[0].startswith("[")][2:]
def col(n):
    i = k.index(n); v = []
    for r in D:
        try: v.append(float(r[i]))
        except Exception: pass
    return v
def med(n):
    if n not in k: return None
    v = col(n); return round(s.median(v), 1) if v else None
f = med("FrameTime"); g = sorted(col("GPUTime")) if "GPUTime" in k else []
z = "%s | %d Bilder | fps %.1f | ms frame %s game %s render %s rhi %s gpu %s | GPU p10/p90 %.1f/%.1f" % (sys.argv[1], len(D), 1000 / f if f else 0, f, med("GameThreadTime"), med("RenderThreadTime"), med("RHIThreadTime"), med("GPUTime"), g[len(g)//10] if g else 0, g[9*len(g)//10] if g else 0)
print(z)
gp = [(med(n), n) for n in k if n.startswith("GPU/") and n not in ("GPU/Total",)]
gp = sorted([x for x in gp if x[0]], reverse=True)[: int(sys.argv[2]) if len(sys.argv) > 2 else 14]
print("   GPU-Durchgaenge (Median ms): " + ", ".join("%s %.2f" % (n[4:], v) for v, n in gp))
open("C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Saved/leistung_mess_1412.txt", "a", encoding="utf-8").write(time.strftime("%H:%M ") + z + "\n   " + ", ".join("%s %.2f" % (n[4:], v) for v, n in gp) + "\n")

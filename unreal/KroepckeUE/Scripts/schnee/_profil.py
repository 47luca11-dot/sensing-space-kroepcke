import sys, re
z = open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
st = max(i for i, l in enumerate(z) if "┏" in l and "LogRHI" in l)
rows = []
for l in z[st:st+4000]:
    if "LogRHI" not in l or "┃" not in l: continue
    t = l.split("Display:", 1)[-1]; teile = t.split("┃")
    name = teile[-2].strip() if len(teile) > 2 else ""
    ms = re.findall(r"([0-9]+\.[0-9]+) ms", t)
    if ms: rows.append((max(float(x) for x in ms), name[:110]))
for r in sorted(rows, reverse=True)[:int(sys.argv[2]) if len(sys.argv) > 2 else 16]: print("%7.3f  %s" % r)

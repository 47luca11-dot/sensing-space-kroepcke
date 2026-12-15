import unreal
r = []
for n in dir(unreal):
    try:
        c = getattr(unreal, n)
        for m in dir(c):
            if "create_widget" in m.lower() or m == "create" and "Widget" in n: r.append(n + "." + m)
    except Exception: pass
print(r[:20])
print([n for n in dir(unreal) if n.lower().startswith("create")][:20])

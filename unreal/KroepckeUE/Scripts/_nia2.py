import unreal
for cn in dir(unreal):
    if "Niagara" in cn or "niagara" in cn.lower():
        c = getattr(unreal, cn)
        try:
            ms = [m for m in dir(c) if not m.startswith("_") and callable(getattr(c, m, None)) and m not in dir(unreal.Object)]
        except Exception: continue
        if any(k in cn for k in ("Library", "Utilities", "Toolset", "Ext")) and ms and len(ms) < 60 and not cn.startswith("NiagaraExt_"):
            print(cn, ms[:40])
print([x for x in dir(unreal) if "Toolset" in x or "toolset" in x][:30])

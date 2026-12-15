import unreal
c = unreal.NiagaraToolset_System
print(c.__doc__[:3000] if c.__doc__ else None)
print([m for m in dir(c) if not m.startswith("__")][:80])

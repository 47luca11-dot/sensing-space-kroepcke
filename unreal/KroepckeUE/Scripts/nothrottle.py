import unreal
c = unreal.load_class(None, "/Script/UnrealEd.EditorPerformanceSettings")
s = unreal.get_default_object(c)
for nm in ["b_throttle_cpu_when_not_foreground", "throttle_cpu_when_not_foreground", "bThrottleCPUWhenNotForeground"]:
    try:
        s.set_editor_property(nm, False); print("gesetzt", nm); break
    except Exception as e: print(nm, "x")

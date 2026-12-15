MESS = dict(name='55 Kontrolle Kroepcke zurueck LUCA1 stop', cmds=['csvprofile stop'])
# Bildrate messen: MESS = dict(name, cmds). Setzt cvars, nimmt CSV-Profil auf (Saved/Profiling/CSV), Ende per zweitem Aufruf
def _mess():
    import unreal, sys
    M = globals().get("MESS", {})
    L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); K = sys.modules.get("spiel.kern")
    pie = L.is_in_play_in_editor(); w = K.S["welt"] if K and pie else unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for c in M.get("cmds", []): unreal.SystemLibrary.execute_console_command(w, c)
    es = unreal.get_default_object(unreal.load_class(None, "/Script/UnrealEd.EditorPerformanceSettings")); dr = "?"
    for nm in ("b_throttle_cpu_when_not_foreground", "throttle_cpu_when_not_foreground", "bThrottleCPUWhenNotForeground"):
        try: dr = es.get_editor_property(nm); break
        except Exception: pass
    p = K.S["pawn"].get_actor_location() if pie else None; f = unreal.SystemLibrary.get_console_variable_float_value
    print("MESS", M.get("name"), "pie", pie, "drosseln", dr, "pos", p and (round(p.x / 100), round(p.y / 100)), "vp", unreal.WidgetLayoutLibrary.get_viewport_size(w) if pie else "",
          {v: f(v) for v in ("r.ScreenPercentage", "t.MaxFPS", "r.VSync", "r.VSyncEditor", "r.Streaming.PoolSize", "r.Lumen.HardwareRayTracing", "r.Nanite.Streaming.StreamingPoolSize")})
_mess()

# Fernsteuerung für PIE-Tests ohne ue_run je Schritt: liest Saved/play_cmd.json (alle 0,2 s) und schreibt Saved/play_status.json.
# Befehle (Liste von Objekten): {"pie":"an"|"aus"}, {"taste":"Enter"}, {"halten":["W","LeftShift"],"s":2.0}, {"maus":[dx,dy],"s":1.0}, {"ende":1}
def _steuer_install():
    import unreal, json, os, time, sys, builtins
    PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    CMD = os.path.join(PROJ, "Saved", "play_cmd.json"); STA = os.path.join(PROJ, "Saved", "play_status.json")
    alt = getattr(builtins, "_play_steuer", None)
    if alt:
        try: unreal.unregister_slate_post_tick_callback(alt)
        except Exception: pass
    Z = {"t": 0.0, "halten": {}, "maus": None}

    def status():
        fps = round(1 / max(1e-4, Z.get("dt", 1)), 1)
        K = sys.modules.get("spiel.kern")
        L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        d = {"zeit": time.strftime("%H:%M:%S"), "fps": fps, "pie": L.is_in_play_in_editor(), "ps_neu": Z.get("ps_neu"), "ps_fehler": Z.get("ps_fehler")}
        if K and K.S:
            S = K.S
            try:
                p = S["pawn"].get_actor_location(); v = S["pawn"].get_velocity()
                d.update(figur=S.get("figur"), pos=[round(p.x), round(p.y), round(p.z)], v=round(v.length()), modus=S.get("modus"),
                         menue=S.get("menue"), yaw=round(S.get("yaw", 0), 1), fehler=S.get("fehler", 0), ui_sperre=S.get("ui_sperre"))
            except Exception as e:
                d["s_fehler"] = str(e)
            ro = S.get("roller")
            d.update(roller={k: ro.get(k) for k in ("kmh", "phase", "akku")} if isinstance(ro, dict) else ro, prompt=S.get("prompt"), roller_n=Z.get("roller_n"))
            H = S.get("hud") or {}
            d.update(phase=H.get("phase"), pause=H.get("pause"), karte=H.get("karte"), wl_info=[H["skylight"].get_editor_property("real_time_capture"), round(H["skylight"].get_editor_property("intensity"), 2), round(H["sonne_k"].get_editor_property("intensity"), 1)] if H.get("skylight") and H.get("sonne_k") else None, res=(H.get("optw") or {}).get("opt-res"), res_cvar=unreal.SystemLibrary.get_console_variable_float_value("r.ScreenPercentage"), widget="w" in H, cursor=H.get("cursor"),
                     vp=[H.get("vw"), H.get("vh"), H.get("dpi"), H.get("uiz")])
            st = sys.modules.get("spiel.start")
            if st: d.update(start_phase=st.ST.get("phase"), wahl=st.ST.get("wahl"), hover=st.ST.get("hover"))
        json.dump(d, open(STA, "w", encoding="utf-8"), default=str)

    def tick(dt):
        Z["t"] += dt; Z["dt"] = Z.get("dt", dt) * 0.95 + dt * 0.05
        jetzt = time.time()
        K = sys.modules.get("spiel.kern")
        if K:
            for k, bis in list(Z["halten"].items()):
                if jetzt > bis: K.TEST["tasten"].discard(k); del Z["halten"][k]
            if Z["maus"] and jetzt > Z["maus"][1]: K.TEST["maus"] = (0.0, 0.0); Z["maus"] = None
        if Z["t"] < 0.2: return
        Z["t"] = 0.0
        if os.path.exists(CMD):
            try:
                cmds = json.load(open(CMD, encoding="utf-8"))
            except Exception:
                return
            os.remove(CMD)
            L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            for c in cmds:
                if c.get("pie") == "an" and not L.is_in_play_in_editor(): L.editor_request_begin_play()
                if c.get("pie") == "aus" and L.is_in_play_in_editor(): L.editor_request_end_play()
                if K and "taste" in c: K.TEST["einmal"].add(c["taste"])
                if K and "halten" in c:
                    for k in c["halten"]: K.TEST["tasten"].add(k); Z["halten"][k] = jetzt + c.get("s", 1.0)
                if K and "maus" in c: K.TEST["maus"] = tuple(c["maus"]); Z["maus"] = (c["maus"], jetzt + c.get("s", 0.5))
                if "test" in c and K: K.TEST.update(c["test"])
                hm = sys.modules.get("spiel.hud"); st = sys.modules.get("spiel.start")
                if "opt" in c and hm and K and K.S:
                    for k, v in c["opt"].items():
                        hm.H["optw"][k] = v; hm.opt_anwenden(K.S, k, v)
                if "st_toast" in c and st: st.toast(c["st_toast"], c.get("s", 1.1))
                if "lade" in c and st: st.ST["lade_t"] = float(c["lade"])
                if "boom" in c and st and st.ST.get("kul"): st.ST["kul"]["spot"] = tuple(c["boom"]); st.ST["kul"]["naechste"] = 0.0
                if "st_klick" in c and st:
                    st.ui_klick(c["st_klick"])
                    if "s" in c: st.ST["toast_bis"] = time.time() + c["s"]
                if "ps" in c and not L.is_in_play_in_editor():          # PlayerStart verschieben (nur Editorwelt, wird zurückgesetzt)
                    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
                    ps = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.PlayerStart)
                    if ps:
                        if c["ps"] == "zurueck":
                            if Z.get("ps0"): ps[0].set_actor_location(Z["ps0"], False, False); Z["ps0"] = None
                        else:
                            if not Z.get("ps0"): Z["ps0"] = ps[0].get_actor_location()
                            ziel = unreal.Vector(*c["ps"])
                            if c.get("rel"):                  # relativ zum Original, Boden per Linientest von oben
                                ziel = Z["ps0"] + ziel
                                try:
                                    tr = unreal.SystemLibrary.line_trace_single(w, ziel + unreal.Vector(0, 0, 8000), ziel - unreal.Vector(0, 0, 8000),
                                                                                unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
                                    if tr: ziel = tr.to_tuple()[4] + unreal.Vector(0, 0, 120)
                                except Exception as e:
                                    Z["ps_fehler"] = str(e)
                            ps[0].set_actor_location(ziel, False, False); Z["ps_neu"] = [round(ziel.x), round(ziel.y), round(ziel.z)]
                if K and c.get("ohne"):                                  # Modul für einen Vergleich herausnehmen (vor pie an), {"mit":1} setzt alles zurück
                    Z.setdefault("module", list(K.MODULE)); K.MODULE[:] = [m for m in Z["module"] if m.__name__ != "spiel." + c["ohne"]]
                if K and c.get("mit") and Z.get("module"): K.MODULE[:] = Z.pop("module")
                if "wl" in c and hm and K and K.S:                       # Wetterlicht live probieren: {"wl":{"Bedeckt":[s,h,sl,w]}}, {} = alt
                    hm.WL = {k: tuple(v) for k, v in c["wl"].items()}; hm.wetter_anwenden(K.S)
                if c.get("zum_roller") and K and K.S:                    # Figur neben den nächsten abgestellten Roller stellen (nur PIE)
                    import math
                    rm = sys.modules.get("spiel.roller"); p = K.S["pawn"].get_actor_location()
                    g = sorted((rm.R.get("geparkt") or []) if rm else [], key=lambda a: (a.get_actor_location() - p).length())
                    Z["roller_n"] = len(g)
                    if g:
                        q = g[0].get_actor_location(); y = math.radians(g[0].get_actor_rotation().yaw)
                        K.S["pawn"].set_actor_location(unreal.Vector(q.x - math.sin(y) * 110, q.y + math.cos(y) * 110, q.z + 110), False, True)
                if c.get("ende"):
                    unreal.unregister_slate_post_tick_callback(builtins._play_steuer); builtins._play_steuer = None
        try: status()
        except Exception as e: open(STA, "w").write('{"fehler": "%s"}' % str(e).replace('"', "'"))

    builtins._play_steuer = unreal.register_slate_post_tick_callback(tick)
    print("Steuerung aktiv")


_steuer_install()

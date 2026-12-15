# PIE-Ablauf für spiel/sound.py: startet PIE, drückt virtuelle Tasten nach Zeitplan, schreibt Saved/Sound/pie_log.json und beendet PIE.
# Aufruf (unter der Editor-Sperre): python sound/lauf.py sound/pie_test.py ["import builtins; builtins._pt=dict(rec=True, nur=[...])"]
def _pie_test():
    import unreal, sys, json, os, time, builtins, traceback, math, ctypes
    PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); AUS = os.path.join(PROJ, "Saved", "Sound", "pie_log.json")
    O = getattr(builtins, "_pt", None) or {}; builtins._pt = None
    K = sys.modules["spiel.kern"]; L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    LAEUFT = bool(O.get("laeuft"))                                  # laeuft=True: im schon laufenden PIE testen, PIE weder starten noch beenden
    if L.is_in_play_in_editor() != LAEUFT: print("PIE läuft bereits, Abbruch" if not LAEUFT else "PIE läuft nicht, Abbruch"); return
    if os.path.exists(AUS): os.remove(AUS)
    if getattr(builtins, "_pt_cb", None):
        try: unreal.unregister_slate_post_tick_callback(builtins._pt_cb)
        except Exception: pass
    if not LAEUFT: K.TEST["ohne_menue"] = True
    K.TEST["tasten"].clear(); Z = {"t0": time.time(), "g0": None, "i": 0, "bis": 0.0, "marken": [], "fehler": [], "ende": 0, "dt": [], "enter": 0.0}
    def T(): return K.S["klang"]
    def hud(): return sys.modules.get("spiel.hud")
    def tasten(*n): K.TEST["tasten"].clear(); K.TEST["tasten"].update(n)
    def opt(k, v): hud().H["optw"][k] = v; hud().opt_anwenden(K.S, k, v)
    def zaehl(): return dict(T()["zahl"])
    def hoch(): K.S["pitch"] = 22.0
    def wand():                                                     # Blick zur nächsten Fassade, 25° nach oben
        s = T()["strahl"]; i = min(range(8), key=lambda q: s[q] if s[q] > 8 else 999); K.S["yaw"] = i * 45.0; K.S["pitch"] = 18.0; Z["wand"] = [i, round(s[i], 1)]
    def feld():                                                     # Materialien des Bodens im Raster
        so = sys.modules["spiel.sound"]; p = K.S["pawn"].get_actor_location(); e = {}; alt = T()["boden"]
        for i in range(-12, 13):
            for j in range(-12, 13):
                x, y = p.x + i * 1000, p.y + j * 1000; tr, h, n, a = K.spur(unreal.Vector(x, y, p.z + 800), unreal.Vector(x, y, p.z - 700))
                if not tr: continue
                T()["mat"] = "?"; b = so.untergrund(K.S, h); e.setdefault(b, {}); e[b][T()["mat"]] = e[b].get(T()["mat"], 0) + 1
        T()["boden"] = alt; Z["feld"] = e
    def rollersim(v, br=0.0, gas=0.0, e=None):
        def f():
            r = next((m for m in K.MODULE if m.__name__.endswith(".roller")), None)      # roller.py waehrenddessen aussetzen, sonst ueberschreibt es S["roller"]
            if r and v is not None: Z["rm"] = (K.MODULE.index(r), r); K.MODULE.remove(r)
            if v is None and Z.get("rm"): K.MODULE.insert(*Z.pop("rm"))
            Z["rollersim"] = "simuliert (Zustand gesetzt, keine echte Fahrt)"
            K.S["roller"] = None if v is None else dict(aktiv=True, tempo_ms=v, last=gas, bremse=br, untergrund="asphalt", stoss=.5); K.S["roller_ereignis"] = list(e or [])
        return f
    def ui(): K.S["ui_ton"] = ["hover", "klick", "auf", "zu", "toast", "regler"]
    def stufe(g, u, e): return lambda: sys.modules["spiel.sound"].lautstaerke(K.S, g, u, e)
    PLAN = [("warten", 4, lambda: tasten()), ("gehen", 5, lambda: tasten("W")), ("rennen", 4, lambda: tasten("W", "LeftShift")), ("rutschen", 2.2, lambda: tasten("W", "LeftShift", "C")),
            ("stehen", 1.5, lambda: tasten()), ("springen", 2, lambda: tasten("SpaceBar")), ("schleichen an", .4, lambda: tasten("C")), ("schleichen", 4, lambda: tasten("W")),
            ("schleichen aus", .4, lambda: tasten("C")), ("scan", 2, lambda: tasten("F")), ("brille an", 1.5, lambda: tasten("N")), ("los", .4, lambda: tasten()), ("brille aus", 1.5, lambda: tasten("N")),
            ("ui", 1.5, ui), ("wand", 1.2, lambda: (tasten("G"), wand())), ("haken", .3, lambda: tasten("G", "R")), ("seil", 2.0, lambda: tasten()), ("einholen", 2.5, lambda: tasten("LeftShift")),
            ("loesen", 3, lambda: tasten("SpaceBar")), ("regen an", 4, lambda: (tasten(), Z.__setitem__("wetter", hud().H["optw"].get("atmo-weather", 0)), opt("atmo-weather", 4))), ("nass gehen", 5, lambda: tasten("W")), ("regen aus", 3, lambda: (tasten(), opt("atmo-weather", Z.get("wetter", 0)))),
            ("roller auf", 1, rollersim(0.0, e=["auf", "staender_hoch", "motor_an"])), ("roller gas", 3, rollersim(3.0, gas=1.0, e=["tritt"])), ("roller schnell", 3, rollersim(5.5, gas=.4)),
            ("klingel", .6, lambda: tasten("B")), ("roller bordstein", 1, rollersim(5.0, e=["bordstein"])), ("roller bremse", 1.5, rollersim(2.5, br=1.0)), ("roller ab", 2.5, rollersim(None, e=["staender_runter", "ab"])),
            ("pause", 2.5, lambda: tasten("Tab")), ("los2", .4, lambda: tasten()), ("pause aus", 2, lambda: tasten("Tab")), ("los3", .3, lambda: tasten()), ("leise", 1.5, stufe(.8, 0.0, 1.0)), ("normal", 1.5, lambda: hud().lautstaerke(K.S)), ("feld", .5, feld)]
    if O.get("nur"): PLAN = [p for p in PLAN if p[0] in O["nur"]]
    def schluss():
        tasten()
        if not LAEUFT: K.TEST["ohne_menue"] = False
        if Z.get("rm"): K.MODULE.insert(*Z.pop("rm"))
        try:
            t = T(); d = {k: t.get(k) for k in ("zahl", "knochen", "rueckfall", "fehler_boden", "ms", "wert", "strahl", "decke", "hall", "boden", "mat")}
            d.update(log=list(t["log"]), fehlt=sorted(t["fehlt"]), laufend=[l.n for l in t["loops"].values() if l.c] + [l.n for l in t["orte"].values() if l.c], geladen=len(K.V.get("klang", {})), s_fehler=K.S.get("fehler", 0))
        except Exception: d = {"ausnahme": traceback.format_exc()}
        dt = sorted(Z["dt"][30:]) or [0]
        d.update(marken=Z["marken"], feld=Z.get("feld"), wand=Z.get("wand"), rollersim=Z.get("rollersim"), rec=Z.get("rec"), fokus=Z.get("fokus"), fehler=Z["fehler"], fps_median=round(1 / max(dt[len(dt) // 2], 1e-4), 1))
        json.dump(d, open(AUS, "w", encoding="utf-8"), ensure_ascii=False, indent=0, default=str)
        unreal.unregister_slate_post_tick_callback(builtins._pt_cb); builtins._pt_cb = None; print("PIE-Test fertig:", AUS)
        if not LAEUFT: L.editor_request_end_play()
    def tick(dt):
        try:
            j = time.time()
            if Z["g0"] is None:
                if j - Z["t0"] > 240: Z["fehler"].append("Start-Zeitüberschreitung"); return schluss()
                if not K.S or K.S.get("menue") or "klang" not in K.S: return
                h = K.S.get("hud") or {}
                if h.get("phase") != "spiel":
                    if j - Z["enter"] > 1.0: Z["enter"] = j; K.TEST["einmal"].add("Enter")
                    return
                Z["g0"] = j; Z["bis"] = j
                if O.get("rec"):
                    try: unreal.AudioMixerLibrary.start_recording_output(K.S["welt"], 0.0); Z["rec"] = "an"
                    except Exception as e: Z["rec"] = "Fehler " + str(e)[:200]
                return
            Z["dt"].append(dt)
            if Z["i"] % 4 == 0 and "fokus" not in Z: Z["fokus"] = unreal.SystemLibrary.get_engine_version()
            if j >= Z["bis"]:
                if Z["i"] >= len(PLAN):
                    if Z.get("rec") == "an" and not Z["ende"]:
                        Z["ende"] = j
                        unreal.AudioMixerLibrary.stop_recording_output(K.S["welt"], unreal.AudioRecordingExportType.WAV_FILE, "pie_mitschnitt", os.path.join(PROJ, "Saved", "Sound")); return
                    if Z["ende"] and j - Z["ende"] < 3: return
                    return schluss()
                n, s, f = PLAN[Z["i"]]; Z["i"] += 1; Z["bis"] = j + s; Z["marken"].append((round(T()["t"], 2), n, round(j - Z["g0"], 2)))
                try: f()
                except Exception: Z["fehler"].append(n + ": " + traceback.format_exc()[-400:])
        except Exception:
            Z["fehler"].append(traceback.format_exc()[-500:])
            if len(Z["fehler"]) > 25: schluss()
    builtins._pt_cb = unreal.register_slate_post_tick_callback(tick); print("PIE-Test gestartet")
    if not LAEUFT: L.editor_request_begin_play()
_pie_test()

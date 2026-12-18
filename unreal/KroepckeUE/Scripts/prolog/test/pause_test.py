# pause_test.py: Pausemenü im Prolog (17.12.2026): Esc mitten im Satz -> Stimme pausiert, Prolog-Zeit steht; Esc -> weiter; Esc + Klick auf PROLOG STARTEN
# (Maus im Spiel auf den Knopf gelegt wie klick_prolog.py, keine echte Maus) -> Prolog von vorn. Protokoll Saved/pausetest.log
import unreal, time, os, spiel.kern as K
pr = K.modul('prolog'); PR = pr.PR; S = K.S; hm = K.modul('hud'); H = hm.H
LOG = os.path.join(K.PROJ, "Saved", "pausetest.log"); open(LOG, "w").close()
def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")
def stimmen():
    r = {}
    for k, c in PR.get("st_kanal", {}).items():
        try: r[k] = str(c.get_play_state()).split(".")[-1] if unreal.SystemLibrary.is_valid(c) else "weg"
        except Exception as e: r[k] = "weg"
    return r
def stand(w): log(w, "pause", H.get("pause"), "phase", PR.get("phase"), "t", round(PR.get("t", 0), 2), "dialog", PR.get("dialog") and PR["dialog"]["i"], "stimmen", stimmen(), "dil", round(unreal.GameplayStatics.get_global_time_dilation(S["welt"]), 4))
Z = {"s": "warte", "t0": time.time()}
def geh(s): Z["s"] = s; Z["t0"] = time.time()
def da(): return time.time() - Z["t0"]
alt_xy = hm.hud_xy
def knopf_mitte():
    s = hm.SP["pz_x_prolog"]; ueber = max(0.0, hm.I["panel"][3] - H["ch"]); pdy = ueber / 2 - H.get("p_scroll", 0.0)
    return (0.5 * H["cw"] + s["el"][0] - 960 + s["el"][2] / 2, 0.5 * H["ch"] + s["el"][1] - 540 + pdy + s["el"][3] / 2)
def tick(dt):
    try:
        s = Z["s"]
        if s == "warte":
            if pr.spricht("dialog") and Z.setdefault("st", time.time()) and time.time() - Z["st"] > 0.4: stand("Satz läuft, drücke Esc"); K.TEST["einmal"].add("Escape"); geh("pause1")
            elif da() > float(getattr(K, "_pt_warte", 40)): log("kein Satz"); geh("weiter_esc")
        elif s == "pause1" and da() > 1.0: stand("1 s Pause"); Z["t1"] = PR.get("t"); geh("pause2")
        elif s == "pause2" and da() > 2.0: stand("3 s Pause"); log("Prolog-Zeit stand still:", PR.get("t") == Z["t1"]); K.TEST["einmal"].add("Escape"); geh("weiter")
        elif s == "weiter" and da() > 0.15: stand("0,15 s nach Weiterspielen"); geh("weiter_esc")
        elif s == "weiter_esc" and da() > 1.0: K.TEST["einmal"].add("Escape"); geh("klick")
        elif s == "klick":
            if da() > 0.8 and "xy" not in Z: Z["xy"] = knopf_mitte(); hm.hud_xy = lambda m, voll=False: Z["xy"]; log("Maus auf PROLOG STARTEN", [round(v) for v in Z["xy"]], "pause", H.get("pause"))
            if da() > 1.0 and not Z.get("lmb"): K.TEST["tasten"].add("LeftMouseButton"); Z["lmb"] = True
            if da() > 1.2 and Z.get("lmb"): K.TEST["tasten"].discard("LeftMouseButton"); geh("danach")          # Maus bleibt bis nach dem Loslassen auf dem Knopf
        elif s == "danach" and da() > 0.6 and hm.hud_xy is not alt_xy: hm.hud_xy = alt_xy; log("nach Klick pause", H.get("pause"))
        elif s == "danach" and da() > 4.0:
            stand("4 s nach Klick"); log("PAUSETEST ENDE"); hm.hud_xy = alt_xy; unreal.unregister_slate_post_tick_callback(Z["h"])
    except Exception as e:
        log("Fehler", repr(e)); hm.hud_xy = alt_xy; unreal.unregister_slate_post_tick_callback(Z["h"])
Z["h"] = unreal.register_slate_post_tick_callback(tick); print("pausetest an")

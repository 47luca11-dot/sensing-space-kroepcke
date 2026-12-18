# Bahnfahrt (10.12.2026): nur in der echten Welt. Wie im Browser (web/js/karte.js, bahnfahrt.js):
#   U-Bahn-Eingang hinunter -> "E · BAHN FAHREN" -> große Karte als Zielwahl "WOHIN WILLST DU?" (Haltestelle anklicken oder 1-6,
#   Esc zurück) -> abblenden -> Fahrt durch den dunklen Tunnel (U-Bahn-Klang, Tunnellampen als Lichtschimmer, Anzeige
#   "NÄCHSTER HALT", E spult vor) -> Ankunft am Ankunftspunkt der Haltestelle.
# In der virtuellen Welt (welten.WE["zustand"] == "virtuell") und während des Prologs fährt keine Bahn.
# Daten: web/assets/city/karte/stationen.json (Eingänge, Ankunft; Spiel-Meter -> UE-cm: X = x*100, Y = z*100, Z = y*100).
# Wageninneres: Streaming-Level /Game/Bahn/L_BahnWagen (Gauß-Splat der Stadtbahn, gebaut in GS_Test/Scripts/bahn_level.py), weit unter
# der Stadt geladen; Kamera BahnKamera im mittleren Türraum (Maus schaut sich um), Tunnellampen (BahnLampe) ziehen an den Fenstern vorbei.
# 17.12. (Luca: „nur Blackscreen“): Der Wagen lud erst bei der Zielwahl; nach dem Leeren des DDC (Platte aufgeräumt) baute UE Mesh + Texturen
# neu und das Spiel stand 55 s im Schwarz. Jetzt: Assets schon beim Spielstart holen (vorrat), Level im Startbildschirm laden, einmal
# kurz einblenden (aufwaermen: Rest-Bau und Shader passieren dort) und unsichtbar bereithalten; sichtbar nur am Eingang und in der Fahrt.
# Abgeblendet wird erst, wenn der Wagen steht; sonst nach WARTE_MAX s kurze Fahrt ohne Wagen (OHNE_DAUER) und normale Ankunft.
import unreal, json, os, math, time, random, traceback
K = None
B = {}
WAG = {}                           # Wagen-Level, überlebt einen Neustart der Sitzung in derselben Welt: welt, ls, wagen, fehlt, warm
DATEI = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "..", "..", "web", "assets", "city", "karte", "stationen.json")
TASTE = "E"
ZIFFERN = ("One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine")
AB, AN = 0.7, 1.1                 # s Abblenden / Aufblenden
WAGEN = "/Game/BahnW/L_BahnWagen"          # gebaut in GS_Test mit BAHN_DD=/Game/BahnW
WAGEN_ORT = (0.0, 0.0, -200000.0)  # cm, weit unter der Stadt (nichts von der Welt im Fenster)
LAMPEN_X = (-500.0, 2600.0)        # cm im Wagenrahmen: Lampen laufen an der ganzen Wagenlänge vorbei
V_MAX = 1500.0                     # cm/s Tunnelfahrt
WARTE_MAX, OHNE_DAUER = 6.0, 4.0   # s: höchstens auf den Wagen warten (Bild bleibt an) / Fahrt ohne Wagen
VORLADEN = ("/Game/BahnW/Quads/SM_BahnQuads_32k", "/Game/BahnW/T_Bahn_P", "/Game/BahnW/T_Bahn_Q", "/Game/BahnW/M_BahnGS", "/Game/BahnW/M_BahnLampe")


def vorrat(V):
    """beim Programmstart (nur -game): fehlt der DDC, baut UE diese Assets im Hintergrund, während die Stadt lädt"""
    if not K.EIGEN: return
    t = time.time()
    try: V["bahn"] = [unreal.load_asset(p) for p in VORLADEN]
    except Exception as e: K.log("bahn vorrat", e); return
    K.log("bahn: Vorrat %d/%d in %.1f s" % (sum(1 for a in V["bahn"] if a), len(VORLADEN), time.time() - t))


def _laden():
    try:
        with open(DATEI, encoding="utf-8") as f: d = json.load(f)
    except Exception as e:
        K.log("bahn: stationen.json fehlt", e); return False
    B["stationen"] = d["stationen"]
    B["eingaenge"] = [e for e in d["eingaenge"] if e.get("menue") is not False]
    return True


def start(S):
    if B.get("drin"): B["welt"] = S["welt"]; _showflags(True)         # Sitzung mitten in der Fahrt neu gestartet
    B.clear(); B.update(phase=None, t=0.0, ziel=None, von=None, dauer=0.0, lampe=0.0, lampe_n=1.0, ton_n=0.0, ton_i=0, gesetzt=False)
    B["ok"] = _laden()
    if WAG.get("welt") != S["welt"].get_path_name(): WAG.clear(); WAG["welt"] = S["welt"].get_path_name()
    if B["ok"] and K.EIGEN: _wagen_laden(S)                         # im Editor (PIE) wie bisher erst am Eingang


def sitzung_ende():
    B.clear(); WAG.clear()


# ---------------------------------------------------------------- Wagen (Splat-Level)
def _wagen_laden(S):
    """Level im Hintergrund laden, unsichtbar (kein Bildaufwand, andere Module finden seine 483 Actors nicht)"""
    if WAG.get("ls") is not None or WAG.get("fehlt"): return
    try:
        r = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], WAGEN, unreal.Vector(*WAGEN_ORT), unreal.Rotator(0, 0, 0))
        ls = r[0] if isinstance(r, tuple) else r
        if not ls: raise RuntimeError("kein Level")
        WAG["ls"] = ls; ls.should_be_visible = False; WAG["t"] = time.time(); K.log("bahn: Wagen lädt")
    except Exception as e:
        WAG["fehlt"] = True; K.log("bahn: Wagen fehlt", e)


def _wagen_sichtbar(S, an):
    _wagen_laden(S); ls = WAG.get("ls")
    if ls is None or WAG.get("an", False) == an: return
    ls.should_be_visible = an; WAG["an"] = an


def _wagen_bereit(S):
    ls = WAG.get("ls")
    if not ls or not WAG.get("an") or not ls.is_level_loaded() or not ls.is_level_visible(): return False
    if WAG.get("wagen"): return True
    GS = unreal.GameplayStatics
    kam = (GS.get_all_actors_with_tag(S["welt"], "BahnKamera") or [None])[0]
    if kam is None: return False
    lampen = list(GS.get_all_actors_with_tag(S["welt"], "BahnLampe"))
    WAG["wagen"] = dict(kam=kam, k0=kam.get_actor_location(), lampen=[(a, a.get_actor_location()) for a in lampen], off=0.0)
    K.log("bahn: Wagen bereit", len(lampen), "Lampen, %.1f s nach dem Laden" % (time.time() - WAG.get("t", time.time())))
    return True


def _aufwaermen(S):
    """einmal je Welt, im Startbildschirm: Level kurz einblenden (wartet auf noch laufende Asset-Bauten, meldet die Shader an), dann verstecken"""
    if WAG.get("warm") or WAG.get("fehlt") or not WAG.get("ls"): return
    if not WAG.get("an"):
        if WAG["ls"].is_level_loaded(): _wagen_sichtbar(S, True)
    elif _wagen_bereit(S):
        WAG["warm"] = True; _wagen_sichtbar(S, False); K.log("bahn: Wagen vorgewärmt")


def menue_tick(S, dt):
    if B.get("phase") is not None: _abbrechen(S)                     # aus der Pause mitten in der Fahrt zurück zum Startbildschirm
    if not K.EIGEN: return
    try: _aufwaermen(S)
    except Exception as e: WAG["warm"] = True; K.log("bahn aufwärmen", e)


def _showflags(an):
    for f in ("Fog", "Atmosphere", "PostProcessMaterial"):
        try: unreal.SystemLibrary.execute_console_command(B["welt"], "ShowFlag.%s %d" % (f, 1 if an else 0))
        except Exception as e: K.log("bahn showflag", f, e)


def _wagen_rein(S):
    W = WAG["wagen"]; B["drin"] = True; W["off"] = 0.0; S["kino"] = True; B["blick"] = [0.0, 0.0]
    S["pawn"].set_actor_hidden_in_game(True); S["cm"].set_movement_mode(unreal.MovementMode.MOVE_NONE, 0)
    S["pc"].set_view_target_with_blend(W["kam"], 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)
    _showflags(False)
    hm = _hud()
    try: hm.mpc("Staub", 0.0); hm.mpc("Regen", 0.0)            # keine Wetterteilchen im Wagen
    except Exception: pass
    K.log("bahn: im Wagen")


def _wagen_raus(S):
    if not B.get("drin"): return
    B["drin"] = False; S["kino"] = False
    S["pc"].set_view_target_with_blend(S["pawn"], 0.0, unreal.ViewTargetBlendFunction.VT_BLEND_LINEAR, 0.0, False)
    S["pawn"].set_actor_hidden_in_game(False); S["cm"].set_movement_mode(unreal.MovementMode.MOVE_WALKING, 0)
    _showflags(True)
    hm = _hud()
    if hasattr(hm, "wetter_anwenden"):
        try: hm.wetter_anwenden(S)
        except Exception as e: K.log("bahn wetter", e)


def _wagen_tick(S, dt, t):
    """Kamera (Maus, Schaukeln), Lampen an den Fenstern vorbei; Tempo: 5 s anfahren, 5 s bremsen"""
    W = WAG["wagen"]; rest = B["dauer"] - t
    v = V_MAX * max(0.0, min(1.0, t / 5.0, rest / 5.0))
    W["off"] = W.get("off", 0.0) + v * dt
    span = LAMPEN_X[1] - LAMPEN_X[0]
    for a, p0 in W["lampen"]:
        lx = (p0.x - WAGEN_ORT[0] - LAMPEN_X[0] + W["off"]) % span + LAMPEN_X[0]
        a.set_actor_location(unreal.Vector(WAGEN_ORT[0] + lx, p0.y, p0.z), False, False)
    dx, dy = S["pc"].get_input_mouse_delta()
    tx, ty = K.TEST["maus"]; sens = K.P["sens"] if hasattr(K, "P") else 0.12
    mf = K.maus_faktor() if hasattr(K, "maus_faktor") else 1.0
    bl = B["blick"]; bl[0] = max(-150.0, min(150.0, bl[0] + (dx * mf + tx * 1.6) * sens)); bl[1] = max(-60.0, min(50.0, bl[1] + (dy * mf + ty * 1.6) * sens))
    k = v / V_MAX; zt = time.time()
    wack = math.sin(zt * 7.3) * 0.35 * k + math.sin(zt * 2.1) * 0.6 * k
    k0 = W["k0"]
    W["kam"].set_actor_location_and_rotation(unreal.Vector(k0.x, k0.y + math.sin(zt * 1.3) * 1.5 * k, k0.z + wack),
                                             unreal.Rotator(roll=math.sin(zt * 1.7) * 0.6 * k, pitch=bl[1] + math.sin(zt * 5.1) * 0.15 * k, yaw=180.0 + bl[0]), False, False)
    hm = _hud()
    hm.H.setdefault("tw", {})["hud"] = -1.0                       # HUD (Kompass, Minikarte, Hilfe) im Wagen ausblenden
    try: hm.mpc("KreuzA", 0.0)
    except Exception: pass


def _hud():
    return K.modul("hud")


def _welt_ok():
    """nur in der echten Welt (auch 'normal' = Spiel ohne Prolog), nicht im Prolog"""
    w = K.modul("welten")
    if w and getattr(w, "WE", {}).get("zustand") == "virtuell": return False
    p = K.modul("prolog")
    if p and getattr(p, "PR", {}).get("phase") not in (None, "fertig"): return False
    return True


def _welt_name():
    try: return K.modul("story").NAMEN["WELT"]
    except Exception:
        p = K.modul("prolog")
        try: return p.ST.NAMEN["WELT"]
        except Exception: return "DER VIRTUELLEN WELT"


def am_eingang(S):
    """Eingang, an dessen Treppe (oder im Vorraum darunter) die Figur steht, sonst None"""
    p = S["pawn"].get_actor_location()
    x, z, fuss = p.x / 100.0, p.y / 100.0, p.z / 100.0 - 0.9
    for e in B.get("eingaenge", []):
        dx, dz = x - e["top"][0], z - e["top"][1]
        s = dx * e["dir"][0] + dz * e["dir"][1]; t = dx * -e["dir"][1] + dz * e["dir"][0]
        Z = e.get("zone")
        if Z and 1.5 < s < Z["s1"] and Z["t0"] - 0.5 < t < Z["t1"] + 0.5 and fuss < e["y_top"] - 0.5: return e
        if not Z and 1.5 < s < 12.0 and abs(t) < 3.6 and fuss < e["y_top"] - 0.5: return e
    return None


def _station(name):
    return next((s for s in B["stationen"] if s["name"] == name), None)


# ---------------------------------------------------------------- Zielwahl (große Karte im Reisemodus)
def _wahl_auf(S, e):
    hm = _hud(); H = hm.H
    B.update(phase="wahl", von=e["station"], hover=None)
    _wagen_sichtbar(S, True)                                       # ist seit dem Startbildschirm geladen, hier nur noch einblenden
    xs = [s["punkt"][0] for s in B["stationen"]]; zs = [s["punkt"][1] for s in B["stationen"]]
    W, Hh = H.get("vcw", 1280), H.get("vch", 800)
    mpp = max((max(xs) - min(xs)) / max(200.0, W - 360.0), (max(zs) - min(zs)) / max(200.0, Hh - 260.0), 0.9)
    H["karte"] = True
    H["karte_view"] = dict(cx=(max(xs) + min(xs)) / 2 + 60 * mpp, cz=(max(zs) + min(zs)) / 2 - 20 * mpp, mpp=mpp)
    hm.ton("auf")
    K.log("bahn: Zielwahl an", e["key"])


def _wahl_zu(S):
    hm = _hud()
    hm.setz("H_ToastText", -900, 0, 1800, 36, anker=(0.5, 0.32)); hm.setz("H_PromptText", -500, 9, 1000, 16, anker=(0.5, 0.58))
    hm.text("H_ToastText", ""); hm.text("H_PromptText", "")


def _stationen_im_bild(H):
    """Bildschirmlage (CSS-px im Voll-Canvas) jeder Haltestelle, wie hud.karte_tick sie zeichnet"""
    v = H.get("karte_view")
    if not v: return []
    W, Hh = H["vcw"], H["vch"]
    x0, z0 = v["cx"] - W / 2 * v["mpp"], v["cz"] - Hh / 2 * v["mpp"]
    return [((s["punkt"][0] - x0) / v["mpp"], (s["punkt"][1] - z0) / v["mpp"]) for s in B["stationen"]]


def _wahl_tick(S, dt):
    hm = _hud(); H = hm.H
    if not H.get("karte"):                                         # Esc/Tab/M: zurück ins Spiel
        _wahl_zu(S); B["phase"] = None; K.log("bahn: Zielwahl abgebrochen"); return
    namen = B["stationen"]
    liste = "  ".join("%d %s" % (i + 1, s["name"].upper()) for i, s in enumerate(namen) if s["name"] != B["von"])
    hm.deck("KarteKopf", 0)
    hm.sicht("HudSkala", True)
    hm.setz("H_ToastText", -900, 26, 1800, 36, anker=(0.5, 0.0)); hm.setz("H_PromptText", -500, 70, 1000, 16, anker=(0.5, 0.0))
    hm.text("H_ToastText", "WOHIN WILLST DU?"); hm.deck("H_ToastText", 1.0); hm.deck("H_Toast", 0)
    hm.text("H_PromptText", liste + "   ·   ESC ZURÜCK"); hm.deck("H_PromptText", 1.0); hm.deck("H_Prompt", 0)
    wahl = None
    mc = hm.hud_xy(hm.maus(S), voll=True); lage = _stationen_im_bild(H); hover = None
    for i, (sx, sy) in enumerate(lage):
        if not mc: break
        ss = hm.SP["ka_st_%d" % i]
        if (mc[0] - sx) ** 2 + (mc[1] - sy) ** 2 < 26 ** 2 or (sx + 8 <= mc[0] <= sx + 16 + ss["el"][2] and sy - 22 <= mc[1] <= sy + 22): hover = i
    for i, s in enumerate(namen):
        hm.deck("KS_%d" % i, 0.35 if s["name"] == B["von"] else (1.0 if i == hover else 0.72))
        hm.deck("KU_%d" % i, 0.35 if s["name"] == B["von"] else 1.0)
    if hover is not None and K.gedrueckt("LeftMouseButton"): wahl = hover
    for i in range(len(namen)):
        if K.gedrueckt(ZIFFERN[i]): wahl = i
    if wahl is None: return
    st = namen[wahl]
    if st["name"] == B["von"]:
        K.toast("DU BIST SCHON AM %s" % st["name"].upper(), 2.0); return
    H["karte"] = False; _wahl_zu(S)
    a, b = _station(B["von"]), st
    d = math.hypot(a["punkt"][0] - b["punkt"][0], a["punkt"][1] - b["punkt"][1]) if a else 600.0
    S["sonder"] = "bahn"                                           # sperrt Grappler, Inventar, Roller, Geländer während der Fahrt
    B.update(phase="warte", t=0.0, warte_t=time.time(), ohne=False, ziel=st, dauer=max(16.0, min(40.0, 12.0 + d / 30.0)), gesetzt=False, ton_i=0, ton_n=0.0, lampe=0.0, lampe_n=1.5)
    hm.ton("zu")
    K.log("bahn: Fahrt %s -> %s, %.0f m, %.0f s" % (B["von"], st["name"], d, B["dauer"]))


# ---------------------------------------------------------------- Fahrt
def _blende(a, hell=0.0):
    hm = _hud()
    w = hm.w("Blende")
    k = max(0.0, min(1.0, hell))
    w.set_color_and_opacity(unreal.LinearColor(0.09 * k, 0.06 * k, 0.03 * k, max(0.0, min(1.0, a))))
    w.set_render_opacity(1.0 if a > 0.001 else 0.0)              # hud/start setzen die Deckkraft der Blende auf 0
    z = -1 if a > 0.001 else 0                                     # unter HudSkala legen, damit "NÄCHSTER HALT" über dem Schwarz steht
    if B.get("blende_z") != z:
        try: w.slot.set_z_order(z); B["blende_z"] = z
        except Exception as e: K.log("bahn blende z", e); B["blende_z"] = z
    hm.sicht("Blende", a > 0.001)


def _klang(name, db=0.0):
    sm = K.modul("sound")
    if sm and hasattr(sm, "spiele"):
        try: return sm.spiele(name, db, kat="e", streu=0.0, dbstreu=0.0)
        except Exception as e: K.log("bahn klang", name, e)
    return None


def _ankommen(S):
    st = B["ziel"]; a = st["ankunft"]
    x, y = a["x"] * 100.0, a["z"] * 100.0
    P = K.modul("prolog"); z = None
    try: z = P.boden(x, y, 6000.0, 12000.0)
    except Exception: pass
    if z is None: z = next((e["y_top"] * 100.0 for e in B["eingaenge"] if e["station"] == st["name"]), 0.0); K.log("bahn: kein Boden gefunden, nehme Eingangshöhe", z)
    yaw = 90.0 - float(a.get("yaw", 0.0))                         # Browser-yaw (Blick (sin, cos) in x/z) -> UE-yaw
    S["pawn"].set_actor_location_and_rotation(unreal.Vector(x, y, z + 100.0), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
    try: S["cm"].stop_movement_immediately()
    except Exception: pass
    S["yaw"] = yaw; S["pitch"] = -4.0
    B["gesetzt"] = True
    K.log("bahn: angekommen", st["name"], round(x), round(y), round(z))


def _fahrt_tick(S, dt):
    hm = _hud(); ph = B["phase"]
    if hm.H.get("pause"): return                                   # Pause (Esc): Fahrt hält an
    B["t"] += dt; t = B["t"]
    S["ui_sperre"] = True                                          # Kamera/Laufen aus (kern liest es im nächsten Frame)
    st = B["ziel"]
    if ph == "warte":                                              # Bild bleibt an, bis der Wagen steht
        if _wagen_bereit(S): B.update(phase="ab", t=0.0)
        elif WAG.get("fehlt") or time.time() - B["warte_t"] > WARTE_MAX:
            K.log("bahn: Wagen nicht bereit, kurze Fahrt ohne Wagen"); B.update(phase="ab", t=0.0, ohne=True, dauer=OHNE_DAUER)
        elif time.time() - B["warte_t"] > 0.3: hm.text("H_ToastText", "DIE BAHN FÄHRT EIN"); hm.deck("H_ToastText", 1.0); hm.deck("H_Toast", 0)
        return
    if ph == "ab":
        _blende(t / AB)
        if t >= AB:
            B.update(phase="fahrt", t=0.0); _klang("stadtbahn_klingel_1", -4.0)
            if not B["ohne"]: _wagen_rein(S); B["rein_t"] = 0.0
        return
    if ph == "fahrt":
        # Tunnellampen: kurzer warmer Schimmer alle 1-3 s, beim Anfahren und Bremsen seltener
        B["lampe_n"] -= dt
        if B["lampe_n"] <= 0:
            rand = min(t, B["dauer"] - t)
            B["lampe"] = 1.0; B["lampe_n"] = random.uniform(0.8, 2.2) * (2.0 if rand < 4.0 else 1.0)
        B["lampe"] = max(0.0, B["lampe"] - dt * 3.2)
        rest = B["dauer"] - t
        if B.get("drin"):
            _wagen_tick(S, dt, t)
            auf = min(1.0, (t - B.get("rein_t", 0.0)) / 0.8)                 # aus dem Schwarz in den Wagen, am Ende wieder schwarz
            _blende(max(1.0 - auf, 1.0 - rest / 0.8 if rest < 0.8 else 0.0))
        else:
            _blende(1.0, B["lampe"])
        B["ton_n"] -= dt
        if B["ton_n"] <= 0 and t < B["dauer"] - 2.0:
            B["ton_i"] = B["ton_i"] % 3 + 1; _klang("ubahn_%d" % B["ton_i"], -2.0); B["ton_n"] = 14.0
        sicht = 1.0 if not B.get("drin") else max(0.0, min(1.0, (6.0 - t) / 1.0, (7.0 - rest) / 1.0))   # im Wagen nur am Anfang und vor dem Halt
        unten = bool(B.get("drin"))                                     # im Wagen: Anzeige unten statt mitten im Bild
        if B.get("text_unten") != unten:
            B["text_unten"] = unten
            if unten: hm.setz("H_ToastText", -900, -70, 1800, 36, anker=(0.5, 1.0)); hm.setz("H_PromptText", -500, -36, 1000, 16, anker=(0.5, 1.0))
            else: hm.setz("H_ToastText", -900, 0, 1800, 36, anker=(0.5, 0.32)); hm.setz("H_PromptText", -500, 9, 1000, 16, anker=(0.5, 0.58))
        hm.text("H_ToastText", ("NÄCHSTER HALT · " if rest > 4.0 else "") + st["name"].upper()); hm.deck("H_ToastText", sicht); hm.deck("H_Toast", 0)
        hm.text("H_PromptText", st.get("linien", "") + "   ·   E VORSPULEN"); hm.deck("H_PromptText", 0.85 if not B.get("drin") else 0.85 * max(sicht, 0.5)); hm.deck("H_Prompt", 0)
        if K.gedrueckt(TASTE) and t > 0.5 and rest > 2.5: B["t"] = B["dauer"] - 2.5
        if t >= B["dauer"]:
            if B.pop("text_unten", False): hm.setz("H_ToastText", -900, 0, 1800, 36, anker=(0.5, 0.32)); hm.setz("H_PromptText", -500, 9, 1000, 16, anker=(0.5, 0.58))
            _blende(1.0); _wagen_raus(S); _ankommen(S); _wagen_sichtbar(S, False); B.update(phase="an", t=0.0); _klang("stadtbahn_klingel_2", -6.0)
        return
    if ph == "an":
        _blende(1.0 - t / AN)
        hm.text("H_ToastText", st["name"].upper()); hm.deck("H_ToastText", max(0.0, 1.0 - t / (AN + 1.5)) if t > AN else 1.0)
        hm.text("H_PromptText", ""); hm.deck("H_PromptText", 0)
        if t >= AN:
            _blende(0.0); B["phase"] = None; S["ui_sperre"] = False; _frei(S)
            K.toast(st["name"].upper(), 2.5)


def _frei(S):
    if S.get("sonder") == "bahn": S["sonder"] = None


def _abbrechen(S):
    """Fahrt ohne Ankunft beenden (zurück im Startbildschirm: Kamera und Figur stellt start.py selbst)"""
    K.log("bahn: Fahrt abgebrochen"); B["welt"] = S["welt"]
    if B.get("drin"): B["drin"] = False; S["kino"] = False; _showflags(True)
    _wahl_zu(S); B.pop("text_unten", None); _blende(0.0); B["phase"] = None; _frei(S); _wagen_sichtbar(S, False)


def _notankunft(S):
    """Fehler während der Fahrt: nie im Schwarz stehen bleiben, sondern am Ziel aussteigen"""
    for f in (_wagen_raus, _ankommen, _wahl_zu, _frei, lambda S_: _wagen_sichtbar(S_, False), lambda S_: _blende(0.0)):
        try: f(S)
        except Exception as e: K.log("bahn Notankunft", e)
    B["phase"] = None; B.pop("text_unten", None); S["ui_sperre"] = False


# ---------------------------------------------------------------- je Frame
def tick(S, dt):
    if not B.get("ok") or not S.get("pawn"): return
    hm = _hud()
    if not hm or "w" not in hm.H: return
    dt = min(0.1, max(0.0, time.time() - B.get("tr", time.time()))); B["tr"] = time.time()     # Echtzeit (Spielzeit läuft bei wenig fps langsamer)
    ph = B["phase"]
    B["welt"] = S["welt"]
    if ph == "wahl": _wahl_tick(S, dt); return
    if ph in ("warte", "ab", "fahrt", "an"):
        try: _fahrt_tick(S, dt)
        except Exception: K.log("bahn Fehler", traceback.format_exc()[-900:]); _notankunft(S)
        return
    if hm.H.get("phase") != "spiel" or hm.H.get("pause") or hm.H.get("karte") or S.get("prompt"): return
    e = am_eingang(S)
    if not e or S.get("sonder"):                                   # weg vom Eingang (oder auf dem Roller, am Seil): Wagen nach 10 s wieder verstecken
        if WAG.get("an") and time.time() - B.get("nah_t", 0.0) > 10.0: _wagen_sichtbar(S, False)
        return
    if not _welt_ok():
        w = K.modul("welten")
        if w and getattr(w, "WE", {}).get("zustand") == "virtuell":
            S["prompt"] = "U-BAHN · IN %s FÄHRT KEINE BAHN" % _welt_name().upper()
        return
    B["nah_t"] = time.time(); _wagen_sichtbar(S, True)              # schon auf der Treppe einblenden, bis zur Zielwahl ist alles da
    S["prompt"] = "E · BAHN FAHREN"
    if K.gedrueckt(TASTE): _wahl_auf(S, e)

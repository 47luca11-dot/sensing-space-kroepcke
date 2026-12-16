# Medienfassaden am Kröpcke (Mo, 16.12.2026): großformatige Werbescreens des Studios aus story.NAMEN (MERIDIAN verkauft TORQ für NOON).
# Umsetzung des Browser-Systems web/js/werbung.js. NOCH NICHT IN UNREAL GETESTET (gebaut auf dem Mac ohne UE) – erste Läufe bitte mit
# Blick auf Saved/spiel_fehler.txt und das Log ("[spiel] werbung …").
#
# Bau: Scripts/werbung/ue_werbung_bau.py (Materialien, Videospieler, Nachlade-Level /Game/Werbung/L_Werbung, Lage-Messung).
# Videos: Content/Movies/Werbung/<id>.mp4 (oben VR-Ebene, unten Code-Ebene, 110-s-Zyklus: 96 s Kampagnen + 14 s Übernahme),
#   Zeitplan + Lichtfarben: Import/werbung/werbung_plan.json, gemessene Lage: Import/werbung/werbung_platz.json.
#
# Zwei Ebenen (Brief "The advertisement of a perfect world"):
#   VR   = die verführerische Oberfläche (virtuelle Welt / mit Brille / normale Karte)
#   Code = was dahinter steckt (Zielgruppensteuerung, Abhängigkeit, Überwachung) – sichtbar
#          · in der Code-Ansicht (holo, Taste Ö: splats.SP["ho"])
#          · in der echten Welt ohne Brille (welten.WE["zustand"] == "real")   -> EBENE["real_ohne_brille"]
#          · kurz, wenn die verschlissene Brille reißt (S["holo_flacker"]), einzelne Kacheln beim Brillen-Glitch (S["brille_glitch"])
#   Der Wechsel läuft als Welle vom Spieler über den Platz (je Screen nach Abstand verzögert), die Fläche bricht in Kacheln auf.
# Übernahme: alle Screens zeigen gleichzeitig Countdown -> Lichtwelle -> Produkt (erste nach 24 s, dann alle 110 s).
# Hero-Screen: öffnet sich bei Launch/Übernahme zu einem Schaukasten (Parallaxe im Shader), das 3D-Produkt tritt heraus;
#   in der Code-Ansicht wird es zum Drahtgitter, Sensor-Kegel zielen auf den Spieler.
# Test (Remote-Python): import spiel.werbung as w; w.info(); w.zur_uebernahme(); K.TEST["werbung_code"] = 1 / 0 / None
import unreal, math, json, os, time
K = None
W = {}
POOL_LEVEL = "/Game/Werbung/L_Werbung"
MEDIEN = "/Game/Werbung/Medien"

WB = dict(
    hell_vr=1.8, hell_code=1.25,  # Leuchtdichte der Ebenen (wie im Browser; der Shader gleicht die Belichtung weitgehend aus)
    anpassung=0.15,               # 0 = Screens leuchten unabhängig von der Augenanpassung, 1 = verhalten sich wie normale Emission
    gamma=1.0,                    # falls die Videos zu blass/zu dunkel wirken (Farbraum der Media-Textur): 2.2 bzw. 1/2.2 probieren
    uebergang=1.15, welle=0.022,  # s Dauer je Screen, s je Meter Abstand (Welle über den Platz)
    flacker_tempo=0.12,           # s: so schnell springt die Code-Ebene beim Reißen der Brille an
    licht=60.0,                   # cd je m² Screenfläche bei voller Helligkeit (Rechtecklicht vor dem Screen)
    sync_s=1.0, sync_toleranz=0.35,   # Videozeit alle sync_s mit dem Spielzyklus vergleichen, ab dieser Abweichung springen
    ruhe_dim=0.6,                 # 'ruhe'-Slots etwas dunkler
)
EBENE = dict(real_ohne_brille=1.0)   # echte Welt ohne Brille: 1 = Code-Ebene (die Wahrheit), 0 = auch dort die schöne Oberfläche
PRODUKT = dict(breite=0.4,          # Anteil der Hero-Breite
               yaw=0.0, neigung=0.0,  # Ausrichtung nachstellen, falls das Modell anders liegt (Grad)
               vor=(-120.0, 320.0))   # cm vor der Bildebene: Start, Ende


def _f(fn, *a):
    try: return fn(*a)
    except Exception as e:
        if W.get("fehler", 0) < 12: K.log("werbung", getattr(fn, "__name__", "?"), e); W["fehler"] = W.get("fehler", 0) + 1
        return None


def vec(x, y, z): return unreal.Vector(x, y, z)


def _pfad(*t): return os.path.join(K.PROJ, *t)


# ---------------- Vorrat / Sitzung ----------------
def vorrat(V):
    V["werbung"] = {}
    try:
        plan = json.load(open(_pfad("Import", "werbung", "werbung_plan.json"), encoding="utf-8"))["screens"]
    except Exception as e:
        K.log("werbung: kein Zeitplan (pipeline/werbung_video/render.mjs)", e); return
    for sid in plan:
        try:
            V["werbung"][sid] = dict(mp=unreal.load_asset(MEDIEN + "/MP_" + sid), src=unreal.load_asset(MEDIEN + "/FMS_" + sid))
        except Exception as e:
            K.log("werbung vorrat", sid, e)
    V["werbung_draht"] = _lade("/Game/Werbung/Material/M_Werbung_Draht")


def _lade(p):
    try: return unreal.load_asset(p)
    except Exception: return None


def start(S):
    W.clear()
    W.update(T=0.0, bereit=False, ls=None, screens={}, code=0, code_seit=-99.0, flacker=0.0, produkt=None, kegel=[], fehler=0,
             sync_t=0.0, licht_t=0.0, versuch=0.0)
    try:
        W["plan"] = json.load(open(_pfad("Import", "werbung", "werbung_plan.json"), encoding="utf-8"))["screens"]
        W["platz"] = json.load(open(_pfad("Import", "werbung", "werbung_platz.json"), encoding="utf-8"))
    except Exception as e:
        K.log("werbung: Zeitplan/Lage fehlen (Scripts/werbung/ue_werbung_bau.py)", e); W["aus"] = True; return
    s0 = next(iter(W["plan"].values()))
    W["Z"] = float(s0["zyklus"]); W["inhalt"] = float(s0["takeover"]["ab"]); W["tk_dauer"] = float(s0["takeover"]["dauer"])
    W["erste"] = float(s0["takeover"]["erste"])
    try:
        if list(unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "WerbungSchirm")):
            W["ls"] = True; raise StopIteration                       # Sitzungs-Neustart in derselben Welt: Level ist schon da
        r = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], POOL_LEVEL, vec(0, 0, 0), unreal.Rotator(0, 0, 0))
        W["ls"] = (r[0] if isinstance(r, tuple) else r) or False
        K.log("werbung: Level lädt", W["ls"])
    except StopIteration:
        pass
    except Exception as e:
        K.log("werbung: Level fehlt (Scripts/werbung/ue_werbung_bau.py bauen)", e); W["ls"] = False
    for sid, m in K.V.get("werbung", {}).items():                 # Videos starten (laufen in Schleife, Zeit wird nachgeführt)
        mp, src = m.get("mp"), m.get("src")
        if mp and src:
            _f(mp.set_looping, True)
            _f(mp.open_source, src)


def sitzung_ende():
    for m in (K.V.get("werbung", {}) if K else {}).values():
        mp = m.get("mp")
        if mp:
            try: mp.close()
            except Exception: pass
    W.clear()


def _finden(S):
    """Actors aus L_Werbung einsammeln, MIDs anlegen (einmal, sobald das Level da ist)"""
    if not W.get("ls") or time.time() < W["versuch"]: return False
    W["versuch"] = time.time() + 0.5
    welt = S["welt"]
    alle = list(unreal.GameplayStatics.get_all_actors_with_tag(welt, "WerbungSchirm"))
    if not alle: return False
    for sid, meta in W["plan"].items():
        schirme = list(unreal.GameplayStatics.get_all_actors_with_tag(welt, "WerbungSchirm_" + sid))
        if not schirme: continue
        c0 = schirme[0].static_mesh_component
        mid = _f(c0.create_dynamic_material_instance, 0, c0.get_material(0), "") or _f(c0.create_dynamic_material_instance, 0)
        if mid is None: continue
        for a in schirme[1:]: _f(a.static_mesh_component.set_material, 0, mid)        # gebogener Screen: alle Streifen teilen sich eine MID
        for n, v in (("HellVR", WB["hell_vr"]), ("HellCode", WB["hell_code"]), ("Anpassung", WB["anpassung"]), ("Gamma", WB["gamma"])):
            _f(mid.set_scalar_parameter_value, n, v)
        P = W["platz"][sid]
        if P["typ"] == "flat": mitte = P["mitte"]
        else:
            tm = (P["t0"] + P["t1"]) / 2; mitte = (P["mitte"][0] + math.sin(tm) * P["r"], P["mitte"][1] + math.cos(tm) * P["r"], P["mitte"][2] + P["h"] * 50)
        licht = list(unreal.GameplayStatics.get_all_actors_with_tag(welt, "WerbungLicht_" + sid))
        flaeche = (P["w"] * P["h"]) if P["typ"] == "flat" else (P["r"] / 100.0 * abs(P["t1"] - P["t0"]) * P["h"])
        W["screens"][sid] = dict(mid=mid, meta=meta, P=P, mitte=vec(*mitte), mix=0.0, gesetzt={}, tiefe=0.0, dim=1.0,
                                 licht=licht[0].light_component if licht else None, flaeche=flaeche, farbe=[0.0, 0.0, 0.0])
    pr = list(unreal.GameplayStatics.get_all_actors_with_tag(welt, "WerbungProdukt"))
    if pr and "hero" in W["screens"]:
        c = pr[0].static_mesh_component
        try: ext = c.static_mesh.get_bounds().box_extent; breite = max(ext.x, ext.y) * 2.0
        except Exception: breite = 100.0
        W["produkt"] = dict(a=pr[0], c=c, mats=[c.get_material(i) for i in range(c.get_num_materials())], draht=False, k=0.0,
                            basis=(PRODUKT["breite"] * W["platz"]["hero"]["w"] * 100.0) / max(breite, 1.0))
    for a in unreal.GameplayStatics.get_all_actors_with_tag(welt, "WerbungKegel"):
        c = a.static_mesh_component
        W["kegel"].append(dict(a=a, mid=_f(c.create_dynamic_material_instance, 0, c.get_material(0), "")))
    W["bereit"] = bool(W["screens"])
    K.log("werbung: bereit", sorted(W["screens"]), "Produkt", bool(W["produkt"]), "Kegel", len(W["kegel"]))
    return W["bereit"]


# ---------------- Zeitplan ----------------
def zyklus_zeit():
    """Videozeit im 110-s-Zyklus: bei T = erste beginnt die Übernahme (Zyklus-Sekunde inhalt)"""
    return (W["T"] - W["erste"] + W["inhalt"]) % W["Z"]


def slot(sid, v):
    for s in reversed(W["plan"][sid]["plan"]):
        if v >= s["ab"]: return s["id"], v - s["ab"], s["dauer"]
    s = W["plan"][sid]["plan"][0]; return s["id"], v, s["dauer"]


def zur_uebernahme(vorlauf=1.0):
    """Test: Spielzeit so setzen, dass die Übernahme in vorlauf s beginnt (Videos springen beim nächsten Abgleich)"""
    W["T"] = W["erste"] - vorlauf; W["sync_t"] = 99.0


def _sekunden(ts):
    try: return float(unreal.MathLibrary.get_total_seconds(ts))
    except Exception:
        try: return ts.ticks / 1e7
        except Exception: return None


def _videos_abgleichen(v):
    for sid, m in K.V.get("werbung", {}).items():
        mp = m.get("mp")
        if not mp: continue
        try:
            if not mp.is_playing():
                mp.play(); continue
            ist = _sekunden(mp.get_time())
            if ist is None: continue
            d = (ist - v + W["Z"] / 2) % W["Z"] - W["Z"] / 2
            sb = W.setdefault("seek_bis", {})                  # nach einem Sprung 3 s Ruhe (Sprung landet am Keyframe / get_time hinkt)
            if abs(d) > WB["sync_toleranz"] and W["T"] >= sb.get(sid, 0.0):
                mp.seek(unreal.MathLibrary.from_seconds(v)); sb[sid] = W["T"] + 3.0
        except Exception as e:
            if W.get("fehler", 0) < 12: K.log("werbung Video", sid, e); W["fehler"] = W.get("fehler", 0) + 1


# ---------------- Ebene ----------------
def _code_soll(S):
    t = K.TEST.get("werbung_code")
    if t is not None: return 1 if t else 0
    ho = 0.0
    sp = K.modul("splats")
    if sp:
        try: ho = float(sp.SP.get("ho", 0.0))
        except Exception: ho = 0.0
    real = False
    wm = K.modul("welten")
    if wm and wm.WE.get("zustand") == "real":
        sc = K.modul("scan")
        try: brille = bool(sc and sc.getragen(S))
        except Exception: brille = False
        real = (not brille) and EBENE["real_ohne_brille"] > 0.5
    return 1 if (ho > 0.5 or real) else 0


def _setz(s, n, v, eps=0.003):
    alt = s["gesetzt"].get(n)
    if alt is not None and (alt == v or (abs(alt - v) < eps and v not in (0.0, 1.0))): return
    s["gesetzt"][n] = v; _f(s["mid"].set_scalar_parameter_value, n, v)


# ---------------- je Bild ----------------
def tick(S, dt):
    if W.get("aus") or "plan" not in W: return
    jetzt = time.time(); rdt = min(0.5, max(0.0, jetzt - W.get("uhr", jetzt))); W["uhr"] = jetzt   # echte Uhr: Videos laufen weder in Zeitlupe
    # noch langsamer, wenn kern dt bei Rucklern auf 0,05 s begrenzt
    W["T"] += rdt
    if not W["bereit"] and not _finden(S): return
    v = zyklus_zeit()
    W["sync_t"] += rdt
    if W["sync_t"] >= WB["sync_s"]: W["sync_t"] = 0.0; _videos_abgleichen(v)
    # Ebene
    soll = _code_soll(S)
    if soll != W["code"]:
        W["code"] = soll; W["code_seit"] = W["T"]
        S.setdefault("ui_ton", []).append("auf" if soll else "zu")
    fl = bool(S.get("holo_flacker")) and time.time() < S.get("holo_flacker_ende", 0.0)
    W["flacker"] = min(1.0, W["flacker"] + rdt / WB["flacker_tempo"]) if fl else max(0.0, W["flacker"] - rdt / 0.2)
    glitch = float(S.get("brille_glitch", 0.0) or 0.0)
    p = S["pawn"].get_actor_location()
    licht_jetzt = W["T"] >= W["licht_t"]
    if licht_jetzt: W["licht_t"] = W["T"] + 0.125
    for sid, s in W["screens"].items():
        dist = (s["mitte"] - p).length() / 100.0
        if W["T"] >= W["code_seit"] + dist * WB["welle"]:
            s["mix"] += max(-rdt / WB["uebergang"], min(rdt / WB["uebergang"], W["code"] - s["mix"]))
        mix = max(s["mix"], W["flacker"])
        _setz(s, "Mix", mix); _setz(s, "Glitch", glitch, 0.02)
        kid, kt, kd = slot(sid, v)
        s["kid"], s["kt"], s["kd"] = kid, kt, kd
        s["dim"] += ((WB["ruhe_dim"] if kid == "ruhe" else 1.0) - s["dim"]) * min(1.0, rdt * 2.0)
        _setz(s, "Dim", s["dim"], 0.01)
        if sid == "hero":                                     # Schaukasten öffnet sich bei Launch und Übernahme
            offen = (kid == "launch" and 1.2 < kt < kd - 1.2) or (kid == "takeover" and 7.2 < kt < kd - 0.9)
            s["tiefe"] += ((2.6 if offen else 0.0) - s["tiefe"]) * min(1.0, rdt * 1.6)
            if s["tiefe"] < 0.01: s["tiefe"] = 0.0
            _setz(s, "Tiefe", s["tiefe"], 0.005)
        if licht_jetzt and s["licht"] is not None: _licht(s, v, mix)
    if W["produkt"]: _produkt(S, rdt, v, p)


def _licht(s, v, mix):
    fa = s["meta"]["farben"]; n = max(1, len(fa["vr"])); i = int(v / W["Z"] * n) % n     # Einträge gleichmäßig über den Zyklus
    a, b = fa["vr"][i], fa["code"][i]
    c = [((a[k] * (1 - mix) + b[k] * mix) ** 2.2) for k in range(3)]
    for k in range(3): s["farbe"][k] += (c[k] - s["farbe"][k]) * 0.5
    c = s["farbe"]; lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; mx = max(c[0], c[1], c[2], 1e-4)
    hell = WB["hell_vr"] * (1 - mix) + WB["hell_code"] * mix
    lc = s["licht"]
    _f(lc.set_light_color, unreal.LinearColor(c[0] / mx, c[1] / mx, c[2] / mx, 1.0), False)
    _f(lc.set_intensity, WB["licht"] * lum * hell * s["flaeche"] * s["dim"])


def _produkt(S, dt, v, p):
    pr = W["produkt"]; s = W["screens"]["hero"]; P = s["P"]
    kid, kt = s["kid"], s["kt"]
    soll, lt = 0.0, 0.0
    if kid == "launch" and 3.0 < kt < 9.4: soll, lt = 1.0, kt - 3.0
    if kid == "takeover" and 7.6 < kt < 13.2: soll, lt = 1.0, kt - 7.6
    pr["k"] += (soll - pr["k"]) * min(1.0, dt * (1.4 if soll else 2.5))
    k = pr["k"]; an = k > 0.01
    if an != pr.get("an"):
        pr["an"] = an; _f(pr["a"].set_actor_hidden_in_game, not an)
        for kg in W["kegel"]: kg["an"] = False; _f(kg["a"].set_actor_hidden_in_game, True)
    if not an: return
    raus = k * k * k * (k * (k * 6 - 15) + 10)                 # smootherstep
    nx, ny = P["n"][0], P["n"][1]; m = P["mitte"]; T = W["T"]
    vor = PRODUKT["vor"][0] + (PRODUKT["vor"][1] - PRODUKT["vor"][0]) * raus
    z = -P["h"] * 100 * 0.14 + 25 * math.sin(T * 0.6)
    ort = vec(m[0] + nx * vor, m[1] + ny * vor, m[2] + z)
    yaw = math.degrees(math.atan2(ny, nx)) - 90.0 + PRODUKT["yaw"] + math.degrees(-1.1 * math.exp(-lt * 0.45) + 0.28 * math.sin(lt * 0.5))
    sk = pr["basis"] * (0.55 + 0.45 * raus)
    _f(pr["a"].set_actor_location_and_rotation, ort, unreal.Rotator(roll=0.0, pitch=PRODUKT["neigung"], yaw=yaw), False, True)
    _f(pr["a"].set_actor_scale3d, vec(sk, sk, sk))
    # Code-Ansicht: Drahtgitter + Sensor-Kegel auf den Spieler
    c = s["mix"]
    draht = c > 0.5 and K.V.get("werbung_draht") is not None
    if draht != pr["draht"]:
        pr["draht"] = draht
        for i, mt in enumerate(pr["mats"]): _f(pr["c"].set_material, i, K.V["werbung_draht"] if draht else mt)
    kegel_an = c > 0.02
    rx, ry = ny, -nx
    kopf = vec(p.x, p.y, p.z + 70.0)
    for i, kg in enumerate(W["kegel"]):
        if kg.get("an") != kegel_an: kg["an"] = kegel_an; _f(kg["a"].set_actor_hidden_in_game, not kegel_an)
        if not kegel_an: continue
        ziel = vec(kopf.x + rx * (i - 1) * 900.0, kopf.y + ry * (i - 1) * 900.0, kopf.z - (0.0 if i == 1 else 150.0))
        d = ziel - ort; L = max(d.length(), 1.0); dn = vec(d.x / L, d.y / L, d.z / L)
        b = (0.07 if i == 1 else 0.12) * L / 100.0 * 2.0
        _f(kg["a"].set_actor_location_and_rotation, vec(ort.x + d.x / 2, ort.y + d.y / 2, ort.z + d.z / 2),
           unreal.MathLibrary.make_rot_from_z(vec(-dn.x, -dn.y, -dn.z)), False, True)   # Spitze (+Z des Kegels) am Produkt
        _f(kg["a"].set_actor_scale3d, vec(b, b, L / 100.0))
        if kg.get("mid"): _f(kg["mid"].set_scalar_parameter_value, "Kraft", 0.35 * c * k)


# ---------------- Test ----------------
def info():
    if "plan" not in W: return {"aus": True}
    v = zyklus_zeit() if "Z" in W else None
    return dict(T=round(W["T"], 1), v=round(v, 1) if v is not None else None, code=W["code"], flacker=round(W["flacker"], 2), bereit=W["bereit"],
                screens={sid: dict(kamp=s.get("kid"), t=round(s.get("kt", 0), 1), mix=round(s["mix"], 2), tiefe=round(s["tiefe"], 2))
                         for sid, s in W["screens"].items()},
                produkt=round(W["produkt"]["k"], 2) if W.get("produkt") else None)

# Passanten in NOON (15.12.2026, Platzhalter-Menschen): Level /Game/Prolog/L_PrologMenge (Bau: Scripts/passanten/bau.sh), Wege Import/passanten/wege.json
# (gitter_spiel.txt + wege.py). Laufen nur in den NOON-Szenen des Prologs. Neue Meshes: ue_menge.MESHES. Abschalten: Saved/passanten_aus.flag
# Regie: Glitch -> alle stehen still; Durchsage -> alle bleiben stehen und schauen zur Uhr, nach Mos Sturz laufen sie weiter, als wäre nichts gewesen;
# Abmelden (O) -> die Nächsten bleiben stehen, drehen sich zum Spieler und kommen näher; einer läuft immer wieder dieselben Meter ("Schleife").
# 16.12.: Körper sind jetzt die Splat-Scans (passanten_splat.py), die SkeletalMesh-Platzhalter bleiben als unsichtbarer Rückfall im Level
import unreal, math, json, os, random, importlib
K = None; SPL = None
LEVEL = "/Game/Prolog/L_PrologMenge"; PHASEN = ("virtuell", "uhr", "tuer", "abmelden")
PA = {}
GEH_BLEND = 1.0            # Blend-Space-Wert je cm/s Tempo
DREH = 210.0               # Grad/s


def start(S):
    global SPL
    try:
        from spiel import passanten_splat as m; SPL = importlib.reload(m); SPL.K = K
    except Exception as e: SPL = None; K.log("Splat-Passanten Modul", e)
    PA.clear(); PA["aus"] = os.path.exists(os.path.join(K.PROJ, "Saved", "passanten_aus.flag"))


def _laden(S):
    try:
        d = json.load(open(os.path.join(K.PROJ, "Import", "passanten", "wege.json"), encoding="utf-8"))
        PA["kn"] = d["knoten"]; PA["von"] = {}
        for w in d["wege"]: PA["von"].setdefault(w["a"], []).append(w)
        r = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], LEVEL, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        PA["ls"] = r[0] if isinstance(r, tuple) else r; K.log("Passanten laden", PA["ls"], len(d["wege"]), "Wege")
        if not PA["ls"]: PA["aus"] = True
        elif SPL: SPL.laden(S)
    except Exception as e: PA["aus"] = True; K.log("Passanten", e)


def _neuer_weg(p, a=None, mitten=False):
    von = PA["von"]; a = a if a in von else random.choice(list(von)); w = random.choice(von[a])
    for _ in range(4):                                             # nicht gleich wieder zurück
        if w["b"] != p.get("alt"): break
        w = random.choice(von[a])
    p.update(w=w["p"], ziel=w["b"], alt=a, s=random.uniform(0, len(w["p"]) - 2) if mitten else 0.0)


def _bereit(S):
    A = list(unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], "PrologPassant")); L = []
    for i, a in enumerate(A):
        c = a.skeletal_mesh_component; p = dict(a=a, c=c, i=i, v0=random.uniform(122, 160), v=0.0, seit=0.0, seit0=random.choice((-1, 1)) * random.uniform(20, 210), steh=0.0, yaw=random.uniform(-180, 180), x=0.0, y=0.0, z=0.0, weich=0.0, partner=None)
        best = None
        for _ in range(3):                                         # am Anfang lieber rund um die Uhr als am Rand
            _neuer_weg(p, mitten=True); q = p["w"][int(p["s"])]; d = math.hypot(q[0], q[1])
            if best is None or d < best[0]: best = (d, dict(p))
        p.update(best[1]); L.append(p)
        try: p["an"] = c.get_anim_instance()
        except Exception: p["an"] = None
    for i in range(0, min(14, len(L) - 1), 2):                      # sieben Paare gehen nebeneinander
        L[i + 1].update(partner=L[i], v0=L[i]["v0"])
    if L:                                                          # die Schleife: immer dieselben Meter in der Nähe der Ankunft
        pr = K.modul("prolog"); x, y = pr.LICHTUNG; best = None
        for W in PA["von"].values():
            for w in W:
                for k in range(0, len(w["p"]) - 17, 4):
                    q = w["p"][k + 8]; d = abs(math.hypot(q[0] - x, q[1] - y) - 650)
                    if best is None or d < best[0]: best = (d, w["p"][k:k + 17])
        if best: L[-1].update(w=best[1], s=0.0, schleife=0, v0=146.0, seit0=0.0)
    PA["spl"] = bool(L) and bool(SPL) and SPL.bereit(S, L); PA["L"] = L; PA["bild"] = 0; K.log("Passanten bereit", len(L), "Anim", type(L[0]["an"]).__name__ if L else None); _zeigen(False)


def _zeigen(an):
    PA["an"] = an
    if PA.get("spl") and not an: SPL.statist_zeigen(False)
    for p in PA.get("L", []):
        if PA.get("spl"): SPL.zeigen(p, an); an_ = False                  # Platzhalter bleiben verborgen
        else: an_ = an
        p["a"].set_actor_hidden_in_game(not an_); p["c"].set_component_tick_enabled(an_)


def _ort(p):
    w = p["w"]; s = max(0.0, min(len(w) - 1.001, p["s"])); k = int(s); f = s - k; a, b = w[k], w[k + 1]
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1.0; dx /= L; dy /= L; frei = max(0.0, min(a[3], b[3]) - 45.0)
    q = max(-frei, min(frei, p["seit"])); return a[0] + (b[0] - a[0]) * f - dy * q, a[1] + (b[1] - a[1]) * f + dx * q, a[2] + (b[2] - a[2]) * f, math.degrees(math.atan2(dy, dx))


def _dreh(p, ziel, dt, v=DREH):
    d = (ziel - p["yaw"] + 180) % 360 - 180; p["yaw"] += max(-v * dt, min(v * dt, d)); return abs(d)


def _murmeln(S, pr, P0):
    """im Vorbeigehen aufgeschnappte Sätze, nur wenn gerade niemand spricht (seit 17.12. verteilt saetze.py sie, das hier ist der Rückfall)"""
    Z = getattr(pr.ST, "PASSANTEN", []); t = PA["t"]
    if pr.PR.get("phase") not in ("virtuell", "uhr") or getattr(pr, "SZ", None) or pr.PR.get("dialog") is not None or pr.PR.get("uhr_dialog") or PA["m_i"] >= len(Z) or t < PA["m_t"]: return
    for p in PA["L"]:
        if math.hypot(p["x"] - P0.x, p["y"] - P0.y) < 450 and not p.get("gesagt") and "schleife" not in p:
            p["gesagt"] = True; PA["m_t"] = t + 11.0; pr.sagen([("PASSANT", Z[PA["m_i"]])]); PA["m_i"] += 1; return


# ---------------------------------------------------------------- Leute im Rauch (Luca 16.12.: alle sind körperlich in der echten Welt)
# Fünf der Passanten irren mit Brille zwischen Aufzug und Kiosk umher (Bereiche: Scripts/passanten/smog_orte.py). Sie gehen, bleiben stehen, drehen sich
# grundlos um, sehen den Spieler nicht. Es sind dieselben Körper wie später in der virtuellen Welt.
RAUCH_PHASEN = ("lift", "smog", "kiosk", "kiosk_aus")


def _r_zeigen(p, an):
    if PA.get("spl"): SPL.zeigen(p, an)
    else:
        p["a"].set_actor_hidden_in_game(not an); p["c"].set_component_tick_enabled(an)
        if an: p["c"].set_scalar_parameter_value_on_materials("Brille", 1.0); PA["br"] = None      # unten in der echten Welt tragen alle das Gerät sichtbar


def _wer(p): return p["sp"]["n"] if PA.get("spl") else p["i"]          # ohne Scans (Level nicht gebaut) laufen die alten Figuren


def _rauch_an(S):
    J = json.load(open(os.path.join(K.PROJ, "Import", "passanten", "smog_orte.json"), encoding="utf-8"))["orte"]; L = PA["L"]; mit = [p["partner"] for p in L if p["partner"] is not None]
    frei = [p for p in L[:-1] if p["partner"] is None and "schleife" not in p and not any(p is q for q in mit)]; R = []; n = None
    for o in J:
        p = next((q for q in frei if _wer(q) != n and _wer(q) not in [_wer(r) for r in R[-2:]]), frei[0]); frei.remove(p); n = _wer(p); k = 0; q = o["punkte"][k]
        p.update(x=float(q[0]), y=float(q[1]), z=float(q[2]), v=0.0, yaw=random.uniform(-180, 180), r=dict(o=o, k=k, ziel=None, alt=None, steh=random.uniform(0, 2.5), blick=None, bt=0.0, tempo=(p["sp"]["j"]["tempo"] if PA.get("spl") else 135.0) * random.uniform(.5, .8), gesagt=False))
        _r_zeigen(p, True); R.append(p)
    PA["rauch"] = R; PA["r_t"] = 4.0; PA["r_nah"] = False; PA["r_i"] = 0; K.log("Leute im Rauch", [(_wer(p), round(p["x"]), round(p["y"])) for p in R])


def _rauch_weg():
    if SPL: SPL.statist_zeigen(False)
    for p in PA.pop("rauch", None) or []:
        _r_zeigen(p, False); p.pop("r", None); _neuer_weg(p, mitten=True); p.update(v=0.0, weich=0.0, steh=0.0, seit=0.0); p.pop("sprung", None)


def _rauch_tick(S, pr, dt):
    R = PA["rauch"]; P0 = S["pawn"].get_actor_location(); PA["bild"] += 1; PA["r_t"] -= dt
    for i, p in enumerate(R):
        r = p["r"]; Q = r["o"]["punkte"]; dx, dy = P0.x - p["x"], P0.y - p["y"]; d = math.hypot(dx, dy); soll = 0.0; blick = p["yaw"]
        w = math.radians(p["yaw"]); vor = (dx * math.cos(w) + dy * math.sin(w)) / max(d, 1.0)
        if d < 125 and vor > .3 and abs(P0.z - p["z"]) < 260 and r["steh"] <= 0: r.update(steh=random.uniform(.9, 1.8), ziel=None, weg=True, blick=None)      # stößt fast an: hält an, weicht aus, schaut nicht hin
        if r["steh"] > 0:
            r["steh"] -= dt; r["bt"] -= dt
            if r["bt"] <= 0 and not r.get("weg"): r["bt"] = random.uniform(1.4, 3.6); r["blick"] = p["yaw"] + random.uniform(-110, 110)
            blick = p["yaw"] if r["blick"] is None else r["blick"]
        else:
            if r["ziel"] is None:
                N = r["o"]["nachbarn"][r["k"]] or [0]; N = [k for k in N if k != r["alt"]] or N
                r["ziel"] = max(N, key=lambda k: math.hypot(Q[k][0] - P0.x, Q[k][1] - P0.y)) if r.pop("weg", False) else random.choice(N)
            q = Q[r["ziel"]]; ex, ey = q[0] - p["x"], q[1] - p["y"]; e = math.hypot(ex, ey); blick = math.degrees(math.atan2(ey, ex)); ab = abs((blick - p["yaw"] + 180) % 360 - 180)
            soll = r["tempo"] * (1.0 if ab < 35 else .35 if ab < 80 and e > 150 else 0.0)
            if e < 40:
                r.update(alt=r["k"], k=r["ziel"], ziel=None)
                if random.random() < .55: r.update(steh=random.uniform(2.0, 6.5), bt=random.uniform(.4, 1.5), blick=None)
        p["v"] += max(-170 * dt, min(110 * dt, soll - p["v"])); _dreh(p, blick, dt, 85.0); w = math.radians(p["yaw"]); p["x"] += math.cos(w) * p["v"] * dt; p["y"] += math.sin(w) * p["v"] * dt
        if (PA["bild"] + i) % 5 == 0:
            tr, h, n, a = K.spur(unreal.Vector(p["x"], p["y"], p["z"] + 70), unreal.Vector(p["x"], p["y"], p["z"] - 90))
            if tr and h.z - p["z"] < 35: r["bz"] = h.z
        p["z"] += (r.get("bz", p["z"]) - p["z"]) * min(1.0, dt * 9)
        if d < PA.get("r_reich", 480.0) and pr.PR.get("phase") == "smog" and pr.PR.get("dialog") is None and PA["r_t"] <= 0 and not r["gesagt"]:
            r["gesagt"] = True; PA["r_t"] = 9.0; Z = pr.ST.SMOG_MURMELN
            if not PA["r_nah"]: PA["r_nah"] = True; pr.sagen(pr.ST.SMOG_NAH)
            elif PA["r_i"] < len(Z): pr.sagen([("PASSANT", Z[PA["r_i"]])]); PA["r_i"] += 1
    if PA.get("spl"): SPL.tick(S, dt, R, True, False, rauch=True); return
    for p in R:
        p["a"].set_actor_location_and_rotation(unreal.Vector(p["x"], p["y"], p["z"]), unreal.Rotator(roll=0, pitch=0, yaw=p["yaw"] - 90.0), False, True)
        if p["an"] is not None: p["an"].set_blend_space_position(unreal.Vector(p["v"] * GEH_BLEND, 0, 0))


def tick(S, dt):
    if PA.get("aus"): return
    pr = K.modul("prolog"); we = K.modul("welten")
    if not pr or not we: return
    PR = pr.PR; ph = PR.get("phase")
    if not PA.get("ls"):
        if PR.get("pool_ls") and ph not in (None, "laden"): _laden(S)
        return
    if "L" not in PA:
        if PA["ls"].is_level_visible() and not (SPL and SPL.warten()): _bereit(S); PA.update(t=0.0, m_i=0, m_t=4.0)
        return
    if len(PA["L"]) > 20 and not PA.get("r_fehler"):
        try:
            if (ph in RAUCH_PHASEN and not PR.get("aus")) or PR.get("offen") in ("stadt", "raus"):      # 17.12.: auch im freien Spiel nach dem Prolog
                if PA["an"]: _zeigen(False)
                if not PA.get("rauch"): _rauch_an(S)
                _rauch_tick(S, pr, min(dt, .05)); return
            if PA.get("rauch"): _rauch_weg()
        except Exception as e:
            import traceback
            PA["r_fehler"] = True; K.log("Leute im Rauch", e, traceback.format_exc())
            try: _rauch_weg()
            except Exception: pass
    an = (ph in PHASEN and not PR.get("aus")) or PR.get("offen") == "noon"
    if an != PA["an"]:
        _zeigen(an)
        if an: PA.update(t=0.0, m_t=6.0, schl_gesagt=False)
    if not an: return
    dt = min(dt, .05); PA["t"] += dt; PA["bild"] += 1; P0 = S["pawn"].get_actor_location(); L = PA["L"]
    glitch = we.WE.get("zustand") == "real" and ph != "abmelden"; f = PR.get("fremder") or {}
    halt = ph == "tuer" and PR.get("durch_i", -1) >= 0 and not f.get("weg"); ab = min(1.0, PR.get("ab", 0.0) / 4.0) if ph == "abmelden" else 0.0
    if ab > .02:
        nah = sorted(L, key=lambda p: (p["x"] - P0.x) ** 2 + (p["y"] - P0.y) ** 2); zug = {p["i"]: k for k, p in enumerate(nah[:int(ab * 22) + 1])}
    else: zug = {}
    br = bool(pr.npc_brillen_sichtbar(S))                          # AR-Brillen nur im Holo-Modus und in der echten Welt (Lucas Regel)
    if br != PA.get("br"):
        PA["br"] = br
        for p in ([] if PA.get("spl") else L): p["c"].set_scalar_parameter_value_on_materials("Brille", 1.0 if br else 0.0)
    for p in L:
        soll = p["v0"]; blick = None; pa = p["partner"]; k = zug.get(p["i"])
        if p["steh"] > 0: p["steh"] -= dt; soll = 0.0; blick = p.get("blick")
        if glitch: soll = 0.0
        elif halt and PA["t"] > p["i"] % 7 * .11: soll = 0.0; blick = math.degrees(math.atan2(-p["y"], -p["x"]))
        if k is not None:                                          # Abmelden: sie kommen heran
            d = math.hypot(P0.x - p["x"], P0.y - p["y"]); blick = math.degrees(math.atan2(P0.y - p["y"], P0.x - p["x"])); soll = 0.0
            if ab > .12 and d > 190 + 38 * k:
                soll = 105.0; r = math.radians(p["yaw"]); p["x"] += math.cos(r) * p["v"] * dt; p["y"] += math.sin(r) * p["v"] * dt; p["zug"] = True
        elif (PA["bild"] + p["i"]) % 4 == 0:                       # ausweichen: nach rechts, wenn jemand entgegenkommt
            r = math.radians(p["yaw"]); cx, cy = math.cos(r), math.sin(r); aus = 0.0; brems = 1.0
            for q in L + [None]:
                if q is p or (q is not None and (q is pa or q["partner"] is p)): continue
                dx, dy = (P0.x - p["x"], P0.y - p["y"]) if q is None else (q["x"] - p["x"], q["y"] - p["y"])
                if abs(dx) > 260 or abs(dy) > 260: continue
                vor = dx * cx + dy * cy; quer = -dx * cy + dy * cx
                if 0 < vor < 250 and abs(quer) < 75: aus += (75 - abs(quer)) * (-1 if quer > -8 else 1) * 1.25; brems = min(brems, .35 if vor < 75 else 1.0)
            p["aus"] = max(-130.0, min(130.0, aus)); p["brems"] = brems
        soll *= p.get("brems", 1.0) if k is None else 1.0
        p["v"] += max(-260 * dt, min(190 * dt, soll - p["v"]))     # anfahren und bremsen statt rucken
        if k is None:
            if p.pop("zug", False) and p["w"]:                     # zurück auf den Weg: gleitet über den Seitenversatz
                p["sprung"] = True
            z_ = p["seit0"] + p.get("aus", 0.0)
            if pa is not None:                                     # Partner: gleicher Weg, 75 cm daneben
                if p["w"] is not pa["w"]: p["w"] = pa["w"]; p["sprung"] = True
                p["s"] = max(0.0, pa["s"] - .12); z_ = pa["seit"] + 75.0; p["v"] = pa["v"]; p["steh"] = pa["steh"]; p["blick"] = None if pa.get("blick") is None else pa["blick"] + 120
            else: p["s"] += p["v"] * dt / 100.0
            p["seit"] += max(-70 * dt, min(70 * dt, z_ - p["seit"]))
            if pa is None and p["s"] >= len(p["w"]) - 1.5:
                if "schleife" in p:
                    p["s"] = 0.0; p["schleife"] += 1; p["seit"] = p["seit0"]      # springt zurück: derselbe Mann, dieselben Schritte
                    if p["schleife"] >= 2 and not getattr(pr, "SZ", None) and not PA.get("schl_gesagt") and PR.get("dialog") is None and ph == "virtuell" and math.hypot(p["x"] - P0.x, p["y"] - P0.y) < 1800:
                        PA["schl_gesagt"] = True; pr.sagen([pr.ST.SCHLEIFE])
                else:
                    kn = PA["kn"][p["ziel"]]; _neuer_weg(p, p["ziel"]); p["sprung"] = True
                    if not kn[3]: p["steh"] = random.uniform(4, 14); p["blick"] = random.uniform(-180, 180)      # Treffpunkt: kurz verweilen
            x, y, z, gier = _ort(p)
            if p.pop("sprung", False): p["ox"], p["oy"], p["weich"] = p["x"] - x, p["y"] - y, 1.0      # Versatz zum neuen Weg läuft weich aus
            if p["weich"] > 0:
                p["weich"] = max(0.0, p["weich"] - dt / max(1.6, math.hypot(p["ox"], p["oy"]) / 90.0)); e = p["weich"] ** 2 * (3 - 2 * p["weich"]); x += p["ox"] * e; y += p["oy"] * e
            if not glitch: p["x"], p["y"], p["z"] = x, y, z
            if blick is None: blick = gier if soll > 5 or p["v"] > 15 else p["yaw"]
        if not glitch: _dreh(p, blick, dt, DREH if p["v"] > 15 else 120.0)
        if PA.get("spl"): continue
        fern = abs(p["x"] - P0.x) + abs(p["y"] - P0.y) > 6000
        if fern and (PA["bild"] + p["i"]) % 3: continue
        p["a"].set_actor_location_and_rotation(unreal.Vector(p["x"], p["y"], p["z"]), unreal.Rotator(roll=0, pitch=0, yaw=p["yaw"] - 90.0), False, True)
        if p["an"] is not None:
            try: p["an"].set_blend_space_position(unreal.Vector(0.0 if glitch else p["v"] * GEH_BLEND, 0, 0))
            except Exception as e:
                if not PA.get("bl_fehler"): PA["bl_fehler"] = True; K.log("Passanten Blend", e)
    if PA.get("spl"): SPL.tick(S, dt, L, br, glitch)
    _murmeln(S, pr, P0)


def sitzung_ende():
    ls = PA.get("ls"); PA.clear()
    if SPL: SPL.ende()
    if ls:
        try: ls.set_is_requesting_unload_and_removal(True)
        except Exception: pass

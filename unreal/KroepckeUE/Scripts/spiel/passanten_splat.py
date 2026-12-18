# Splat-Passanten (16.12.2026): echte Scans (Natalia, Mo, Jan, Leif) statt der Platzhalter-Menschen. Wege, Tempo und Regie kommen weiter aus passanten.py,
# hier nur die Darstellung. Level /Game/Prolog/L_PassantenSplat (Bau: ../NPC_Bau, Quelle: sensing-space-kroepcke/npc_scans_1612).
# Fehlt das Level oder liegt Saved/passanten_splat_aus.flag, laufen die alten Platzhalter. Neue Person: Import/Splat/npc/NPC_<Name>.json + MI_NPC_<Name>_0..2.
# Bewegung steckt in der Textur T_NPC_<Name>_A (Gehzyklus aus echten Bewegungsdaten + Stehen); hier kommen nur Phase, Anteil Gehen, Licht, Brille an.
import unreal, math, json, os, glob, random
K = None
LEVEL = "/Game/Prolog/L_PassantenSplat"; Z = "/Game/Figuren/Passanten"; PS = {}
NAH, MITTE, NAH_MAX = 700.0, 2300.0, 4      # cm bis zur vollen bzw. mittleren Stufe, höchstens so viele volle Figuren zugleich
HELL = 1.0
ROLLEN = {"carlos": ("carlos_a", 44, "Natalia"), "haendler": ("haendler_a", 45, "Jan")}      # Rolle: (leerer Träger in prolog.PR, Nr. des Paars, Person); Luca 16.12.: Natalia = Riley, Jan = Kioskverkäufer
# Verkäufer umschalten: ein Wort (Jan, Leif oder Mech) in Import/Splat/npc/kiosk_verkaeufer.txt, gilt ab dem nächsten Spielstart. Wer im Kiosk steht, läuft nicht noch einmal herum.
LICHT_KIOSK = (1.0, .90, .79)                 # im Laden ist es heller als draußen im Rauch
BRILLE_KIOSK = False                          # der Verkäufer trägt keine AR-Brille, sonst ist sein Gesicht im Gespräch verdeckt (True = wie alle anderen)


def laden(S):
    PS.clear()
    try: wer = open(os.path.join(K.PROJ, "Import", "Splat", "npc", "kiosk_verkaeufer.txt"), encoding="utf-8-sig").read().split()[0]
    except Exception: wer = "Jan"
    ROLLEN["haendler"] = ("haendler_a", 45, wer.capitalize())
    if os.path.exists(os.path.join(K.PROJ, "Saved", "passanten_splat_aus.flag")): return
    try:
        J = {os.path.basename(f)[4:-5]: json.load(open(f)) for f in sorted(glob.glob(os.path.join(K.PROJ, "Import", "Splat", "npc", "NPC_*.json")))}
        if not J or not os.path.exists(os.path.join(K.PROJ, "Content", "Prolog", "L_PassantenSplat.umap")): K.log("Splat-Passanten: nicht gebaut, Platzhalter"); return
        for n, j in J.items():
            j["mi"] = [unreal.load_asset("%s/MI_NPC_%s_%d" % (Z, n, l)) for l in range(3)]; j["ms"] = unreal.load_asset("%s/MI_NPCSchatten_%s" % (Z, n)); j["sn"] = unreal.load_asset("%s/SM_NPCSchatten_%s" % (Z, n)); j["tempo"] = j["schritt"] * j["skal"] / j["dauer"]
        PS["netz"] = [unreal.load_asset(Z + "/SM_NPCQuads_%d" % l) for l in range(3)]
        if not all(PS["netz"]) or not all(all(j["mi"]) and j["ms"] and j["sn"] for j in J.values()): K.log("Splat-Passanten: Assets unvollständig, Platzhalter"); return
        r = unreal.LevelStreamingDynamic.load_level_instance(S["welt"], LEVEL, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)); PS["ls"] = r[0] if isinstance(r, tuple) else r; PS["J"] = J
    except Exception as e: PS.clear(); K.log("Splat-Passanten", e)


def warten():
    """True, solange das Level noch lädt"""
    return bool(PS.get("ls")) and not PS["ls"].is_level_visible()


def bereit(S, L):
    """den Passanten aus passanten.py ihre Splat-Körper geben; True, wenn alle einen haben"""
    if not PS.get("ls"): return False
    G = {}
    for tag, f in (("PassantSplat", "q"), ("PassantSchatten", "s")):
        for a in unreal.GameplayStatics.get_all_actors_with_tag(S["welt"], tag):
            nr = next((int(str(t)[4:]) for t in a.tags if str(t).startswith("PNr_")), None)
            if nr is not None: G.setdefault(nr, {})[f] = (a, a.static_mesh_component)
    if len([g for g in G.values() if len(g) == 2]) < len(L): K.log("Splat-Passanten: nur", len(G), "Körper für", len(L)); return False
    wer = [n for n in PS["J"] if n != S.get("figur") and n != ROLLEN["haendler"][2]] or list(PS["J"])          # wer gespielt wird, läuft nicht noch einmal herum
    for i, p in enumerate(L):
        n = wer[(i + i // len(wer)) % len(wer)]; j = PS["J"][n]; g = G[i]; sk = unreal.Vector(j["skal"], j["skal"], j["skal"])
        p["sp"] = dict(n=n, j=j, a=g["q"][0], c=g["q"][1], sa=g["s"][0], sc=g["s"][1], st=2, geh=random.uniform(0, j["geh"]), steh=random.uniform(0, j["steh"]), w=0.0, li=None, so=1.0)
        g["q"][1].set_static_mesh(PS["netz"][2]); g["q"][1].set_material(0, j["mi"][2]); g["s"][1].set_static_mesh(j["sn"]); g["s"][1].set_material(0, j["ms"])
        for a in (g["q"][0], g["s"][0]): a.set_actor_scale3d(sk); a.set_actor_enable_collision(False)
        if "schleife" not in p: p["v0"] = j["tempo"] * random.uniform(.94, 1.06)      # jeder in seinem eigenen Schritt, sonst rutschen die Füße
    for p in L:
        if p.get("partner") is not None: p["v0"] = p["partner"]["v0"]
    PS["stat"] = {}
    for rolle, (_, nr, n) in ROLLEN.items():                               # überzählige Paare: feste Rollen
        g = G.get(nr); j = PS["J"].get(n)
        if not g or len(g) != 2 or not j or nr < len(L) or n == S.get("figur"): continue
        PS["stat"][rolle] = dict(rolle=rolle, x=0.0, y=0.0, z=0.0, yaw=0.0, v=0.0, an=False, sp=dict(n=n, j=j, a=g["q"][0], c=g["q"][1], sa=g["s"][0], sc=g["s"][1], st=2, geh=0.0, steh=0.0, w=0.0, li=None, so=1.0))
        g["q"][1].set_static_mesh(PS["netz"][2]); g["q"][1].set_material(0, j["mi"][2]); g["s"][1].set_static_mesh(j["sn"]); g["s"][1].set_material(0, j["ms"])
        for a in (g["q"][0], g["s"][0]): a.set_actor_scale3d(unreal.Vector(j["skal"], j["skal"], j["skal"])); a.set_actor_enable_collision(False)
    if "haendler" in PS["stat"]: PS["stat"]["haendler"]["sp"]["c"].set_translucent_sort_priority(60)      # nach den durchsichtigen Regalleisten zeichnen, sonst scheinen sie durch ihn durch
    K.log("Splat-Rollen", {r: p["sp"]["n"] for r, p in PS["stat"].items()}); PS["L"] = L; PS["bild"] = 0; K.log("Splat-Passanten bereit", len(L), {n: sum(p["sp"]["n"] == n for p in L) for n in wer}); return True


def zeigen(p, an):
    for a in (p["sp"]["a"], p["sp"]["sa"]): a.set_actor_hidden_in_game(not an)


def statist_da(rolle="carlos"):
    """für prolog.py: gibt es für diese Rolle einen Splat-Scan?"""
    return rolle in (PS.get("stat") or {})


def statist_zeigen(an, p=None):
    for q in ([p] if p else (PS.get("stat") or {}).values()):
        if q["an"] != an: q["an"] = an; zeigen(q, an)


def _statist():
    """Riley und der Verkäufer folgen ihrem leeren Träger in prolog.PR: Ort, Blickrichtung und Sichtbarkeit kommen von dort"""
    pr = K.modul("prolog"); PR = getattr(pr, "PR", None) or {}; R = []
    for rolle, p in (PS.get("stat") or {}).items():
        a = PR.get(ROLLEN[rolle][0]) if PR.get(rolle) == p["sp"]["n"] else None
        try: an = a is not None and unreal.SystemLibrary.is_valid(a) and not a.get_editor_property("hidden")
        except Exception: an = False
        statist_zeigen(an, p)
        if an: o = a.get_actor_location(); p.update(x=o.x, y=o.y, z=o.z, yaw=a.get_actor_rotation().yaw + 90.0); R.append(p)
    return R


def _licht(S, p, dt, spur):
    """Farbton wie bei der Spielfigur (splats._licht), aber Sonne/Schatten am Ort des Passanten"""
    q = p["sp"]; B = PS.get("basis")
    if B is None: return (1.0, 1.0, 1.0)
    him, son, nacht, tag, sonne, f = B
    if spur and f is not None and sonne > .02:
        a = unreal.Vector(p["x"], p["y"], p["z"] + 130); b = unreal.Vector(a.x - f.x * 30000, a.y - f.y * 30000, a.z - f.z * 30000)
        t = unreal.SystemLibrary.line_trace_single(S["welt"], a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [S["pawn"]], unreal.DrawDebugTrace.NONE, True); q["so"] = 0.0 if t is not None and t.to_tuple()[0] else 1.0
    z = tuple(nacht[i] + (him[i] + son[i] * sonne * q["so"] - nacht[i]) * tag for i in range(3)); a = q["li"] or z; k = min(1.0, dt * 3.0); q["li"] = tuple(a[i] + (z[i] - a[i]) * k for i in range(3)); return q["li"]


def _basis(S):
    import sys
    h = sys.modules.get("spiel.hud"); H = h.H if h else {}; o = H.get("optw") or {}; w = h.WETTER[max(0, min(4, int(round(o.get("atmo-weather", 0)))))] if h else None
    el = h.sonnenstand(H["doy"], o.get("atmo-time", 15.5))[0] if h and H.get("doy") else 30.0
    tag = max(0.0, min(1.0, (el + 6.0) / 8.0)); sonne = max(0.0, min(1.0, el / 6.0)) * (min(1.0, w[3]) if w else 1.0); tief = max(0.0, min(1.0, 1.0 - el / 14.0))
    PS["basis"] = ((.50, .54, .60), (.50, .46 - .10 * tief, .40 - .20 * tief), (.33, .30, .265), tag, sonne, H["sonne"].get_actor_forward_vector() if H.get("sonne") else None)


def _stufe(q, l):
    if q["st"] == l: return
    q["st"] = l; q["c"].set_static_mesh(PS["netz"][l]); q["c"].set_material(0, q["j"]["mi"][l])


def tick(S, dt, L, br, still, cam=None, rauch=False):
    """nach der Bewegung in passanten.py: Lage, Schrittphase, Licht, Detailstufe"""
    PS["bild"] += 1; b = PS["bild"]; L = L + _statist()
    if b % 15 == 1:
        try: _basis(S)
        except Exception as e:
            if not PS.get("li_f"): PS["li_f"] = True; K.log("Splat-Passanten Licht", e)
    if cam is None: cam = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0).get_camera_location()
    for p in L: p["sp"]["d"] = math.sqrt((p["x"] - cam.x) ** 2 + (p["y"] - cam.y) ** 2 + (p["z"] + 100 - cam.z) ** 2)
    sp = K.modul("splats"); ho = float(getattr(sp, "SP", {}).get("ho", 0.0) or 0.0) if sp else 0.0; PS["ho"] = ho
    if b % 6 == 1:
        for p in L:                                                      # Holo-Modus: die Schattenhülle schreibt Custom Depth (Stencil 0) wie bei der Hauptfigur -> gleiche Hologramm-Darstellung
            q = p["sp"]; h = (ho > .02 or rauch) and q["d"] < 9000                # rauch: der Smog liest die Tiefe der Figur aus Custom Depth
            if h != q.get("cd", False): q["cd"] = h; q["sc"].set_render_custom_depth(h); q["sc"].set_custom_depth_stencil_value(0)
        nah = sorted(L, key=lambda p: p["sp"]["d"] * (.85 if p["sp"]["st"] == 0 else 1.0))
        for r, p in enumerate(nah):
            q = p["sp"]; d = q["d"]; _stufe(q, 0 if r < NAH_MAX and d < NAH * (1.15 if q["st"] == 0 else 1.0) else 1 if d < MITTE * (1.1 if q["st"] <= 1 else 1.0) else 2)
    for i, p in enumerate(L):
        q = p["sp"]; j = q["j"]
        if not still:                                                   # Glitch: alles friert ein, auch der Atem
            v = p["v"]; q["geh"] = (q["geh"] + v * dt / (j["schritt"] * j["skal"]) * j["geh"]) % j["geh"]; q["steh"] = (q["steh"] + dt / 6.0 * j["steh"]) % j["steh"]
            z = max(0.0, min(1.0, (v - 8.0) / 55.0)); q["w"] += max(-dt * 3.5, min(dt * 3.5, z - q["w"]))
        if q["d"] > 6000 and (b + i) % 3: continue
        o = unreal.Vector(p["x"], p["y"], p["z"]); r = unreal.Rotator(roll=0, pitch=0, yaw=p["yaw"] - 90.0); li = (LICHT_KIOSK if p.get("rolle") == "haendler" else (.45, .45, .45)) if rauch else _licht(S, p, dt * (3 if q["d"] > 6000 else 1), b % len(L) == i)
        if ho > 0.0: li = tuple(a + (.82 - a) * ho for a in li)          # wie splats.zeichnen: das Hologramm leuchtet selbst
        c0 = unreal.Vector4(q["geh"], q["steh"], q["w"] * q["w"] * (3 - 2 * q["w"]), 1.0 if br and (BRILLE_KIOSK or p.get("rolle") != "haendler") else 0.0)
        q["a"].set_actor_location_and_rotation(o, r, False, True); q["sa"].set_actor_location_and_rotation(o, r, False, True)
        q["c"].set_custom_primitive_data_vector4(0, c0); q["sc"].set_custom_primitive_data_vector4(0, c0); q["c"].set_custom_primitive_data_vector4(4, unreal.Vector4(li[0] * HELL, li[1] * HELL, li[2] * HELL, 1.0))


def gestalt(p, x, y, z, yaw):
    """einzelne stehende Figur für smog.py (Brille sichtbar, im Smog dunkel)"""
    q = p["sp"]; _stufe(q, 1); o = unreal.Vector(x, y, z); r = unreal.Rotator(roll=0, pitch=0, yaw=yaw - 90.0); c0 = unreal.Vector4(0.0, 0.0, 0.0, 1.0)
    for a in (q["a"], q["sa"]): a.set_actor_location_and_rotation(o, r, False, True)
    for c in (q["c"], q["sc"]): c.set_custom_primitive_data_vector4(0, c0)
    q["c"].set_custom_primitive_data_vector4(4, unreal.Vector4(.45, .45, .45, 1.0)); zeigen(p, True)


def ende():
    ls = PS.get("ls"); PS.clear()
    if ls:
        try: ls.set_is_requesting_unload_and_removal(True)
        except Exception: pass

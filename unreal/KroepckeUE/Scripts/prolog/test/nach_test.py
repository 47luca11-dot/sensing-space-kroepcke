# t.sh datei nach_test.py: spielt die Wege NACH dem Prolog durch (nachher.py): Dach -> Aufzug runter -> Smog-Stadt -> Aufzug hoch -> Kapsel -> TORQ -> NOON
# -> abmelden -> Kapsel -> hinaus. Läuft er noch im Prolog, überspringt er ihn (Rücktaste-Weg). Schreibt Saved/nachtest.log, Ende = "NACHTEST ZU ENDE"
import unreal, math, time, os, spiel.kern as K
pr = K.modul("prolog"); PR = pr.PR; S = K.S; LOG = os.path.join(K.PROJ, "Saved", "nachtest.log"); open(LOG, "w").close()
if getattr(K, "_nt", None): K._nt["aus"] = True
B = K._nt = dict(i=0, t=time.time(), t0=time.time(), z=None, ft={}, fz=time.time(), alt=None, um=0)
def log(*a): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")
def pos(): return S["pawn"].get_actor_location()
def da(): return time.time() - B["t"]
def taste(k): K.TEST["einmal"].add(k)
def lauf(x, y, nah=110.0):
    p = pos(); d = math.hypot(x - p.x, y - p.y); w = math.degrees(math.atan2(y - p.y, x - p.x)); j = time.time()
    if B["alt"] is None: B["alt"] = (p.x, p.y, j)
    if j - B["alt"][2] > 1.5:
        if math.hypot(p.x - B["alt"][0], p.y - B["alt"][1]) < 50: B["um"] += 1; log("  hängt bei", round(p.x), round(p.y), round(p.z)); taste("SpaceBar"); B["uz"] = j + 1.0
        B["alt"] = (p.x, p.y, j)
    if B.get("uz", 0) > j: w += 60 if B["um"] % 2 else -60
    S["yaw"] = w; S["pitch"] = -8.0; K.TEST["tasten"].add("W"); return d < nah
def schau(n):
    z = pr.kapsel_dinge()[n]; c = PR["kam"].get_actor_location(); d = z - c
    PR["kam_dy"] = ((math.degrees(math.atan2(d.y, d.x)) - PR["kam_yaw0"] + 180) % 360) - 180; PR["kam_dp"] = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
def wart(z, s=40): return (lambda: PR.get("offen") == z and da() > 0.3, s)
L = PR.get("lift_o")
def z_(n): return PR.get("offen") == n
def drueck(k, pause=1.5):
    if time.time() - B.get("d", 0) > pause: B["d"] = time.time(); taste(k)
def s_start():
    if PR.get("offen"): return True
    if not B.get("sp"): B["sp"] = 1; pr._schluss(S, True)
def s_dach(): return da() > 4
def s_zumlift():
    q = PR["lift_o"]; p = pos()
    if not B.get("wp") and not lauf(-680.0, q.y, 60): return False
    B["wp"] = 1; return lauf(q.x, q.y, 110)
def s_lift():
    drueck("E", 3.0); return bool(pr.NA.NA.get("lift"))
def s_fahrt(): return not pr.NA.NA.get("lift") and da() > 1
def s_stadt():
    if da() < 5: lauf(-4843.0, 1769.0)
    return da() > 7
def s_zurueck(): return lauf(PR["lift_o"].x, PR["lift_o"].y, 120)
def s_zurluke():
    f = pr.NA._fuss()[0]; p = pos()
    if not B.get("wp2") and not lauf(-680.0, PR["lift_o"].y, 70): return False
    B["wp2"] = 1; return lauf(f.x, f.y, 130)
def s_rein(): drueck("E", 3.0); return z_("rein")
def s_kapsel(): return z_("kapsel") and da() > 2
def s_torq(): schau("geraet" if PR.get("bett") else "schlauch"); drueck("E", 2.0); return z_("boot")
def s_noon(): return z_("noon") and da() > 1
def s_noonlauf():
    if da() > 4: lauf(300.0, 500.0)
    return da() > 12
def s_ab(): K.TEST["tasten"].add("O"); return z_("kapsel")
def s_kapsel2(): return da() > 3
def s_raus(): schau("luke"); drueck("E", 2.0); return z_("raus")
def s_draussen():
    if z_("stadt") and da() > 1: K.TEST["tasten"].add("W")
    return z_("stadt") and da() > 5
F = [(s_start, 30), (s_dach, 10), (s_zumlift, 40), (s_lift, 12), (s_fahrt, 40), (s_stadt, 20), (s_zurueck, 40), (s_lift, 12), (s_fahrt, 40), (s_zurluke, 50), (s_rein, 12), (s_kapsel, 12), (s_torq, 12), (s_noon, 30),
     (s_noonlauf, 20), (s_ab, 10), (s_kapsel2, 10), (s_raus, 12), (s_draussen, 15)]
# ---- Endtest-Teil: K._nt_teil = "bahn" -> Aufzug runter, zu Fuß zum U-Bahn-Eingang, Bahn zum Hauptbahnhof, Brille/Scan/Holo, Geländer, Bahn zurück
BA = lambda: K.modul("bahn")
def eing(name):
    p = pos(); return min((e for e in BA().B["eingaenge"] if e["station"] == name), key=lambda e: math.hypot(e["top"][0] * 100 - p.x, e["top"][1] * 100 - p.y))
def hinein(name):
    e = B.get("ein") or eing(name); B["ein"] = e; x, y = e["top"][0] * 100, e["top"][1] * 100; dx, dy = e["dir"]
    if BA().am_eingang(S): B["ein"] = None; B["vor"] = 0; return True
    if not B.get("vor"):
        if B["um"] - B.get("um0", 0) > 5: log("  zu oft hängen geblieben: setze die Figur vor den Eingang"); B["um0"] = B["um"]; pr._setze_figur(S, unreal.Vector(x - dx * 200, y - dy * 200, e["y_top"] * 100 + 120), math.degrees(math.atan2(dy, dx))); B["vor"] = 1
        elif lauf(x - dx * 250, y - dy * 250, 90): B["vor"] = 1
    else: lauf(x + dx * 500, y + dy * 500, 60)
def s_hin(): return hinein("Kröpcke")
def waehle(name):
    ph = BA().B["phase"]
    if ph is None: drueck("E", 2.5); return False
    if ph == "wahl":
        if da() > 3: drueck(BA().ZIFFERN[[s["name"] for s in BA().B["stationen"]].index(name)], 2.0)
        return False
    return True
def s_wahl(): return waehle("Hauptbahnhof")
def fahrt_(name):
    b = BA().B
    if b["phase"] == "fahrt" and not B.get("fa"): B["fa"] = 1; log("  Fahrt, ohne Wagen:", b.get("ohne"), "Dauer", b.get("dauer"), "drin", b.get("drin"))
    if b["phase"] is None: B["fa"] = 0; p = pos(); log("  angekommen", b.get("ziel", {}).get("name"), round(p.x), round(p.y), "ui", S.get("ui_sperre"), "sonder", S.get("sonder")); return True
def s_bahn(): return fahrt_("Hauptbahnhof")
def s_hbf():
    a = B.setdefault("hy", S["yaw"]); p = pos(); lauf(p.x + 500 * math.cos(math.radians(a)), p.y + 500 * math.sin(math.radians(a)), 1)
    if da() > 7: B.pop("hy"); return True
def s_brille():
    if da() < .5: drueck("N", 5)
    return da() > 6
def s_scan():
    if da() < .5: drueck("F", 5)
    return da() > 7
def s_brilleaus():
    if da() < .5: drueck("N", 5)
    return da() > 3
def s_gelaender():
    R = K.V["rails"]; g = K.modul("gelaender").G
    if B.get("gz") is None:
        p = pos(); L = [r for r in R if r["pts"][0][2] - r["pts"][-1][2] > 120] or R; r = min(L, key=lambda r: math.dist((p.x, p.y, p.z), r["pts"][0])); q = r["pts"][0]; e = r["pts"][1]
        w = math.atan2(e[1] - q[1], e[0] - q[0]); sx, sy = -math.sin(w), math.cos(w); B["gz"] = q; z = None
        for s_ in (110, -110):
            z = pr.boden(q[0] + sx * s_ - math.cos(w) * 60, q[1] + sy * s_ - math.sin(w) * 60, q[2] + 60)
            if z is not None and abs(z - q[2]) < 160: break
        pr._setze_figur(S, unreal.Vector(q[0] + sx * s_ - math.cos(w) * 60, q[1] + sy * s_ - math.sin(w) * 60, (z if z is not None else q[2] - 90) + K.hh() + 4), math.degrees(w)); log("  Geländer bei", [round(v) for v in q], "Ende", [round(v) for v in r["pts"][-1]]); B["gw"] = math.degrees(w); return False
    if g.get("aktiv"): B["gl"] = 1; return False
    if B.get("gl"): p = pos(); log("  gerutscht bis", round(p.x), round(p.y), round(p.z), "sonder", S.get("sonder")); B["gl"] = 0; B["gz"] = None; return True
    q = B["gz"]; c = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0).get_camera_location(); t = math.radians(B["gw"]); zx, zy = q[0] + math.cos(t) * 60, q[1] + math.sin(t) * 60
    S["yaw"] = math.degrees(math.atan2(zy - c.y, zx - c.x)); S["pitch"] = math.degrees(math.atan2(q[2] - 30 - c.z, math.hypot(zx - c.x, zy - c.y)))
    if da() > 1.5: drueck("LeftMouseButton", 1.5)
def s_hin2(): return hinein("Hauptbahnhof")
def s_wahl2(): return waehle("Kröpcke")
def s_bahn2(): return fahrt_("Kröpcke")
TEIL = getattr(K, "_nt_teil", "")
if TEIL == "bahn":
    F = [(s_start, 30), (s_dach, 10), (s_zumlift, 40), (s_lift, 12), (s_fahrt, 40), (s_hin, 120), (s_wahl, 25), (s_bahn, 90), (s_hbf, 12), (s_brille, 10), (s_scan, 12), (s_brilleaus, 8), (s_hin2, 120), (s_wahl2, 25), (s_bahn2, 90), (s_hbf, 12), (s_gelaender, 25)]
# ---- K._nt_teil = "fahren": Roller auf/fahren/ab, dann Grappler (zielen, Schuss, lösen); läuft im freien Spiel, egal wo
def s_rollerhin():
    R = K.modul("roller").R; p = pos()
    if B.get("ro") is None:
        a = min(R["geparkt"], key=lambda a: (a.get_actor_location() - p).length()); q = a.get_actor_location(); B["ro"] = 1; z = pr.boden(q.x + 120, q.y, q.z + 250)
        pr._setze_figur(S, unreal.Vector(q.x + 120, q.y, (z if z is not None else q.z) + K.hh() + 4), 180.0); log("  Roller bei", round(q.x), round(q.y), round(q.z)); return False
    return S.get("prompt") == "E · BOLT FAHREN"
def s_rollerauf(): drueck("E", 3.0); return S.get("sonder") == "roller" and da() > 2.5
def s_rollerfahrt():
    if da() < .1: B["rp"] = pos()
    K.TEST["tasten"].add("W"); K.TEST["tasten"].discard("A")
    if da() < 1.6: K.TEST["tasten"].add("A")
    if da() > 7: log("  gefahren %.0f m" % ((pos() - B["rp"]).length() / 100)); return True
def s_rollerab():
    if da() > 3: drueck("E", 3.5)
    return S.get("sonder") is None
def s_grapzielen():
    K.TEST["tasten"].add("RightMouseButton"); G = K.modul("grappler").GS; z = G.get("ziel")
    if da() < .1 and getattr(K, "_nt_platz", None): pr._setze_figur(S, unreal.Vector(*K._nt_platz), 0.0)
    S["pitch"] = 30.0 + 8 * math.sin(da() * .8); S["yaw"] += .4
    if z and z[0] == "ok" and (z[1] - pos()).length() < 1500: z = None
    if z and z[0] == "ok" and da() > 1.5: taste("R"); B["gp"] = pos(); log("  Schuss"); return True
def s_grapzug():
    if da() > .4: K.TEST["tasten"].discard("RightMouseButton")
    B["gm"] = max(B.get("gm", 0), (pos() - B["gp"]).length())
    if 0.6 < da() < 3.5: K.TEST["tasten"].add("LeftShift")
    if da() > 5: log("  am Seil bewegt %.1f m" % (B["gm"] / 100), "seil", S.get("seil"), "sonder", S.get("sonder")); return True
def s_graplos():
    if S.get("sonder") is not None: drueck("SpaceBar", 1.5)
    return S.get("sonder") is None and da() > 4
if TEIL == "fahren": F = [(s_grapzielen, 25), (s_grapzug, 10), (s_graplos, 20)]
def schluss(txt):
    K.TEST["tasten"].clear(); unreal.unregister_slate_post_tick_callback(B["h"])
    for n, f in B["ft"].items():
        f.sort(); log("BILDRATE %-11s Mittel %3.0f  längstes %.2f s  über 50 ms: %d" % (n, len(f) / max(.01, sum(f)), f[-1], sum(x > .05 for x in f)))
    log(txt, "| hängt", B["um"])
def tick(dt):
    if B.get("aus"): K.TEST["tasten"].clear(); unreal.unregister_slate_post_tick_callback(B["h"]); return
    try:
        j = time.time(); d = j - B["fz"]; B["fz"] = j; f, mx = F[B["i"]]; n = f.__name__[2:]; B["ft"].setdefault(n, []).append(d)
        if d > .12: log("  RUCKLER %.2f s bei %s %.1f" % (d, n, da()), PR.get("offen"))
        K.TEST["tasten"].difference_update(("W", "O", "RightMouseButton", "A", "LeftShift"))
        if PR.get("offen") != B["z"]: B["z"] = PR.get("offen"); log("  Zustand", B["z"], "welt", K.modul("welten").WE.get("zustand"))
        fertig = f()
        if not fertig and da() > mx: p = pos(); schluss("NACHTEST ZU ENDE: STEHT bei %s pos %d %d %d offen %s" % (n, p.x, p.y, p.z, PR.get("offen"))); return
        if fertig:
            p = pos(); log("ok %-11s %.1f s pos %d %d %d" % (n, da(), p.x, p.y, p.z), "hinweis", S.get("prompt")); B.update(i=B["i"] + 1, t=time.time(), alt=None)
            if B["i"] >= len(F): schluss("NACHTEST ZU ENDE: ALLES DURCH")
    except Exception as e:
        if str(e) != B.get("f"): B["f"] = str(e); log("FEHLER", repr(e))
B["h"] = unreal.register_slate_post_tick_callback(tick); print("Nachtest an")

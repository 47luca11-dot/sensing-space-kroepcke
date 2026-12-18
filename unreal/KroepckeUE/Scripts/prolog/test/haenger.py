# t.sh datei haenger.py: (K._hg = "grappler" | "ohne"): stellt den Hänger der Screenshot-Sitzung (17.12. 06:06) nach, ohne HighResShot.
# grappler: vom Boden per Grappler auf das Dach bei P ziehen; dann (beide) mit Sprint zur nächsten Dachkante, springen, in der Luft Leertaste (Düsen).
# Schreibt jede Zeile sofort nach Saved/haenger.log (bei einem Hänger steht dort der letzte Schritt), Ende = "HAENGER ENDE".
import unreal, math, time, os, spiel.kern as K
pr = K.modul("prolog"); S = K.S; LOG = os.path.join(K.PROJ, "Saved", "haenger.log"); P = unreal.Vector(-2859.0, -3458.0, 2889.0)
if getattr(K, "_hgz", None): K._hgz["aus"] = True
Z = K._hgz = dict(s="start", t=time.time(), fz=time.time(), n=0, max=0.0, modus=getattr(K, "_hg", "grappler"))
def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")
def pos(): return S["pawn"].get_actor_location()
def da(): return time.time() - Z["t"]
def geh(s): p = pos(); v = S["pawn"].get_velocity(); log("->", s, "pos %d %d %d v %d %d %d" % (p.x, p.y, p.z, v.x, v.y, v.z), "sonder", S.get("sonder"), "seil", S.get("seil")); Z.update(s=s, t=time.time())
def frei(a, b):
    return not unreal.SystemLibrary.line_trace_single(S["welt"], a, b, unreal.TraceTypeQuery.ECC_VISIBILITY, False, [S["pawn"]], unreal.DrawDebugTrace.NONE, True)
def blick(q):
    c = S["pc"].player_camera_manager.get_camera_location(); d = q - c
    S["yaw"] = math.degrees(math.atan2(d.y, d.x)); S["pitch"] = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
def kante():
    p = pos(); best = None
    for i in range(16):
        w = math.radians(i * 22.5)
        for k in range(1, 40):
            r = k * 50.0; z = pr.boden(p.x + math.cos(w) * r, p.y + math.sin(w) * r, p.z + 150, 3000.0)
            if z is None or z < p.z - 90 - 500:
                if best is None or r < best[0]: best = (r, w)
                break
            if z > p.z - 90 + 120: break                          # Wand/Aufbau im Weg
    return best
def tick(dt):
    if Z.get("aus"): K.TEST["tasten"].clear(); unreal.unregister_slate_post_tick_callback(Z["h"]); return
    try:
        j = time.time(); d = j - Z["fz"]; Z["fz"] = j; Z["max"] = max(Z["max"], d)
        if d > .12: log("  RUCKLER %.2f s in %s %.1f" % (d, Z["s"], da()))
        K.TEST["tasten"].difference_update(("W", "LeftShift", "RightMouseButton")); s = Z["s"]
        if s == "start":
            if Z["modus"] == "ohne":
                pr._setze_figur(S, unreal.Vector(P.x, P.y, P.z + 100), 0.0); geh("dach"); return
            for r, i in ((2600, 3), (1800, 3), (2600, 2), (1800, 2)):           # Süden/Südost: Sicht auf die Dachkante bei P
                w = math.radians(i * 30); x, y = P.x + math.cos(w) * r, P.y + math.sin(w) * r; z = pr.boden(x, y, P.z + 2000, 6000.0)
                if z is None or z > P.z - 1200: continue
                h = unreal.SystemLibrary.line_trace_single(S["welt"], unreal.Vector(x, y, z + 170), unreal.Vector(P.x, P.y, P.z + 20), unreal.TraceTypeQuery.ECC_VISIBILITY, False, [S["pawn"]], unreal.DrawDebugTrace.NONE, True)
                if h and (h.to_tuple()[4] - P).length() < 200:
                    Z["ziel"] = h.to_tuple()[4]; pr._setze_figur(S, unreal.Vector(x, y, z + K.hh() + 4), math.degrees(w) + 180); log("Boden-Start", round(x), round(y), round(z), "Ziel", [round(v) for v in (Z["ziel"].x, Z["ziel"].y, Z["ziel"].z)]); geh("zielen"); return
            log("kein freier Boden-Start gefunden"); Z["aus"] = True; log("HAENGER ENDE (abgebrochen)")
        elif s == "zielen":
            K.TEST["tasten"].add("RightMouseButton"); blick(unreal.Vector(Z["ziel"].x, Z["ziel"].y - 60, Z["ziel"].z + 25) if getattr(K, "_hg_hoch", 0) else Z["ziel"])
            z = K.modul("grappler").GS.get("ziel")
            if da() > 1.2 and z and z[0] == "ok": K.TEST["einmal"].add("R"); log("Schuss auf", [round(v) for v in (z[1].x, z[1].y, z[1].z)]); geh("seil")
            elif da() > 8: log("kein Grappler-Ziel", z and z[0]); geh("dach")
        elif s == "seil":
            K.TEST["tasten"].add("LeftShift"); K.TEST["tasten"].add("W")
            if S.get("sonder") is None and da() > 1.5 or da() > 12:
                if getattr(K, "_hg_hoch", 0) and pos().z < P.z - 400: log("nicht oben angekommen (z %d): setze auf das Dach bei P" % pos().z); pr._setze_figur(S, unreal.Vector(P.x, P.y, P.z + 100), 90.0)
                geh("dach")
        elif s == "dach":
            if da() > 1.5:
                k = kante(); Z["k"] = k
                if not k: log("keine Kante gefunden"); Z["aus"] = True; log("HAENGER ENDE"); return
                S["yaw"] = math.degrees(k[1]); S["pitch"] = -5.0; Z["p0"] = pos(); log("Kante in %.1f m" % (k[0] / 100), "Richtung", round(math.degrees(k[1]))); geh("weg")
        elif s == "weg":                                          # Anlauf: erst 4 m zurück, dann mit Sprint zur Kante
            S["yaw"] = math.degrees(Z["k"][1]) + 180; K.TEST["tasten"].add("W")
            if (pos() - Z["p0"]).length() > 400 or da() > 3: S["yaw"] = math.degrees(Z["k"][1]); geh("anlauf")
        elif s == "anlauf":
            K.TEST["tasten"].add("W"); K.TEST["tasten"].add("LeftShift"); p = pos(); q = Z["p0"]; w = Z["k"][1]
            vor = (p.x - q.x) * math.cos(w) + (p.y - q.y) * math.sin(w)
            if vor > Z["k"][0] - 110 or da() > 6: K.TEST["einmal"].add("SpaceBar"); log("Absprung, vor der Kante %.0f cm" % (Z["k"][0] - vor)); geh("luft")
        elif s == "luft":
            K.TEST["tasten"].add("W"); K.TEST["tasten"].add("LeftShift")
            if 0.35 < da() and not Z.get("d2"): Z["d2"] = 1; K.TEST["einmal"].add("SpaceBar"); log("Düsen gezündet", "hat duesen", K.hat("duesen"))
            Z["n"] += 1
            if Z["n"] % 10 == 0: p = pos(); v = S["pawn"].get_velocity(); log("  %.1f s pos %d %d %d vz %d boden %s" % (da(), p.x, p.y, p.z, v.z, S["cm"].is_moving_on_ground()))
            if da() > 2 and S["cm"].is_moving_on_ground(): geh("gelandet")
            elif da() > 14: geh("gelandet")
        elif s == "gelandet":
            if da() > 3: log("längstes Bild %.2f s" % Z["max"]); log("HAENGER ENDE"); Z["aus"] = True
    except Exception as e:
        if str(e) != Z.get("f"): Z["f"] = str(e); log("FEHLER", repr(e))
Z["h"] = unreal.register_slate_post_tick_callback(tick); log("== Lauf", Z["modus"], "Figur", S.get("figur"), "duesen", K.hat("duesen"), "grappler", K.hat("grappler")); print("haenger an")

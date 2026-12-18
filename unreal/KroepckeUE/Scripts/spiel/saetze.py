# Satz-Regie des Prologs (17.12.2026): sorgt dafür, dass jeder Satz aus story.py in einem normalen Durchlauf wirklich fällt.
# Vorher hingen 21 von 95 Sätzen an Zufall, Nähe oder Extra-Tasten (zwei waren unerreichbar). Die Texte bleiben unverändert: die Aufnahme hängt am Wortlaut.
# prolog.py lädt das Modul neben story.py und ruft es nur über _sz(...) auf. Fehlt es oder wirft es einen Fehler, läuft der Prolog wie vorher.
# Regeln: nie in ein laufendes Gespräch, E überspringt wie immer, Wartezeiten sind gedeckelt. Wer schnell weitergeht, wird nicht aufgehalten.
import math, time
K = None; pr = None
FOLGE = ("P0", "G0", "P1", "P2", "S", "G1", "P3", "P4", "G2", "P5")      # NOON: P = Passant, G = Glitch mit Flüstern, S = der Mann in der Schleife
PAUSE = 0.9                # s Ruhe zwischen zwei Sätzen
VIRTUELL_MAX = 42.0        # s, danach geht es auf jeden Fall zur Uhr (der Rest fällt auf dem Weg und nach dem Gespräch)
UHR_MAX = 26.0             # s nach dem Uhr-Gespräch, danach auf jeden Fall "Die Tür"
WEITERTRAGEN = (("dach", "lift"), ("lift", "smog"))      # angefangene Sätze laufen in der nächsten Phase weiter


def neu():
    pr.PR["sz"] = dict(da=set(), fertig=set(), ruhe=0.0, bild=0, wer=set(), d=None, i=0, ant=0.0, rest=None, skip=None, warte={})


def _z():
    if "sz" not in pr.PR: neu()
    return pr.PR["sz"]


def _anteil(d):
    """wie viel der laufenden Zeile ist gesprochen (0..1)"""
    if not d or d.get("warte") or d.get("i", -1) < 0: return 0.0
    if d.get("dv"): return min(1.0, (time.time() - d.get("t0", time.time())) / max(.1, d["dv"]))
    return min(1.0, d.get("t", 0.0) / max(.1, d.get("dauer", 1.0)))


def _text(x): return x[1] if isinstance(x, tuple) else x


def _gesagt(x): return _text(x) in _z()["da"]


def _merken(z):
    """Buch führen, welche Zeilen zu Ende gesprochen (oder vom Spieler weggedrückt) sind"""
    d = pr.PR.get("dialog"); a = z["d"]
    if a is not None:
        bis = min(a["i"], len(a["q"]))
        for k in range(z["i"], bis):
            z["da"].add(a["q"][k][1])
            if k == z["i"]: z["skip"] = (a["q"][k], z["ant"], z["bild"])
        if a is not d and bis == z["i"] and z["ant"] > .85 and z["i"] < len(a["q"]): z["da"].add(a["q"][z["i"]][1])
    z["d"] = d; z["i"] = d["i"] if d else 0; z["ant"] = _anteil(d)


# ---------------------------------------------------------------- Haken in prolog.py
def wechsel():
    """vor jedem Phasenwechsel: was noch nicht gesprochen ist, für die nächste Phase aufheben"""
    z = _z(); d = pr.PR.get("dialog"); R = []; s = z.get("skip")
    if s and s[2] == z["bild"] and s[1] < .7: R.append(s[0])            # dieselbe E-Taste hat Satz und Aufzug ausgelöst: Satz nicht verlieren
    if d and not d.get("fertig"): R += d["q"][d["i"] + (1 if _anteil(d) >= .7 else 0):]
    z["rest"] = (pr.PR.get("phase"), R) if R else None


def vor(zeilen):
    """in sagen(): Sätze ergänzen, die bisher nur auf Extra-Tasten oder gar nicht kamen"""
    ST = pr.ST; z = _z(); L = list(zeilen); D = ST.KAPSEL_DINGE
    if zeilen is ST.NACH_WERBUNG: L[1:1] = [D["schlauch"][1]]
    elif zeilen is ST.KONTO_GEDANKEN: L[2:2] = [D["tv"][1]]
    elif zeilen is ST.LIFT and not _gesagt(D["fenster"][1]): L[0:0] = [D["fenster"][1]]      # Blick vom Dach in den Rauch
    elif zeilen is ST.TUER: L[1:1] = ST.HOLO_REAKTION["FREMDER"]
    r = z.get("rest"); z["rest"] = None
    if r and (r[0], pr.PR.get("phase")) in WEITERTRAGEN and (zeilen is ST.LIFT or zeilen is ST.SMOG): L = list(r[1]) + L
    return L


def fluestern():
    """in _glitch(): die Zeilen zu diesem Glitch (None = stumm)"""
    return _z().pop("fl", None)


def gedanke(i=0):
    """in _holo_reaktion(): nächster noch nicht gesagter Gedanke. "Nobody else sees it." bleibt für die Szene nach Riley"""
    return next((g for g in pr.ST.HOLO_GEDANKEN if not _gesagt(g) and g != pr.ST.HOLO_GEDANKEN[2]), None)


def weiter(was, warte):
    """darf die Szene weitergehen? Wartet höchstens `warte` Sekunden, bis der laufende Satz zu Ende ist"""
    z = _z(); PR = pr.PR; j = PR.get("t_ges", 0.0); t0 = z["warte"].setdefault(was, j)
    if j - t0 > warte: return True
    if PR.get("dialog") is not None: return False
    if was == "kiosk" and not _gesagt(pr.ST.GESTALT[0]) and not z.get("hallo"):
        z["hallo"] = True; pr.sagen(pr.ST.GESTALT); return False        # im Rauch stand niemand: dann ruft er in den Laden
    return True


def kiosk_aus_ende(t):
    return t > 8.5 and (t > 19.0 or (pr.PR.get("dialog") is None and "kiosk_aus" in _z()["fertig"]))


def virtuell_ende(S, t):
    if t <= 22.0 or pr.PR.get("dialog") is not None: return False
    p = S["pawn"].get_actor_location()
    return t > VIRTUELL_MAX or not _offen() or math.hypot(p.x - pr.UHR[0] - 300, p.y - pr.UHR[1] - 250) < 420


def uhr_ende():
    PR = pr.PR
    return PR["t"] - PR["uhr_fertig"] > UHR_MAX or (_gesagt(pr.ST.HOLO_GEDANKEN[2]) and not _offen())


# ---------------------------------------------------------------- Takt
def tick(S, dt):
    z = _z(); z["bild"] += 1; PR = pr.PR; _merken(z); ph = PR.get("phase")
    z["ruhe"] = 0.0 if PR.get("dialog") is not None else z["ruhe"] + dt
    f = {"luke": _luke, "dach": _dach, "smog": _smog, "kiosk_aus": _kiosk_aus, "virtuell": _noon, "uhr": _uhr, "tuer": _tuer}.get(ph)
    if f: f(S, z, PR, PR.get("t", 0.0))


def _luke(S, z, PR, t):
    if PR.get("luke_nach", "dach") == "dach" and "luke" not in z["fertig"]: z["fertig"].add("luke"); pr.sagen([pr.ST.KAPSEL_DINGE["luke"][1]])


def _dach(S, z, PR, t):
    """wer am Aufzug vorbei oder lange herumläuft, bekommt den Hinweis auch ohne Sturz vom Dach"""
    if "dach" in z["fertig"] or z["ruhe"] < PAUSE or S.get("sonder") == "leiter" or not PR.get("lift_o"): return
    p = S["pawn"].get_actor_location(); d = math.hypot(p.x - PR["lift_o"].x, p.y - PR["lift_o"].y); z["dach_d"] = min(d, z.get("dach_d", d))
    if d > z["dach_d"] + 700 or t > 45: z["fertig"].add("dach"); pr.sagen(["Not that way. The lift."])


def _smog(S, z, PR, t):
    pa = K.modul("passanten"); PA = pa.PA if pa else {}; k = PR.get("kiosk"); ST = pr.ST
    if not k: return
    p = S["pawn"].get_actor_location(); d = math.hypot(p.x - k.x, p.y - k.y) / 100.0
    if PA.get("rauch") and not PA.get("r_nah") and z["ruhe"] > .8:      # der erste Satz aus dem Rauch kommt früher, auch von etwas weiter weg
        PA["r_t"] = min(PA.get("r_t", 0.0), 0.0); PA["r_reich"] = 1000.0 if d > 25 else 1600.0
    elif PA.get("r_nah"): PA["r_reich"] = 480.0
    if z["ruhe"] > PAUSE and 6.0 < d < 24.0 and not _gesagt(ST.SMOG_LUFT[0]):
        sm = K.modul("smog")
        if sm: sm.SM["gesagt"] = True
        pr.sagen(ST.SMOG_LUFT)


def _kiosk_aus(S, z, PR, t):
    ST = pr.ST; re = PR.setdefault("hf_reagiert", set())
    if t < 2.6 or z["ruhe"] < .6: return
    if not _gesagt(ST.HOLO_GEDANKEN[0]): pr.sagen([ST.HOLO_GEDANKEN[0]])      # gerade aufgesetzt
    elif "HAENDLER" not in re:
        if z.get("ka") is None: z["ka"] = t; pr.holo_flacker_zwingen(S, 1.2)      # danach reagiert der Verkäufer (_holo_reaktion)
        elif t - z["ka"] > 2.2: re.add("HAENDLER"); pr.sagen(ST.HOLO_REAKTION["HAENDLER"])
    else: z["fertig"].add("kiosk_aus")


def _tuer(S, z, PR, t):
    d = PR.get("dialog")
    if "tuer" in z["fertig"] or not d or d["i"] >= len(d["q"]) or d["q"][d["i"]][1] != pr.ST.HOLO_REAKTION["FREMDER"][0][1]: return
    z["fertig"].add("tuer"); sc = K.modul("scan")                        # "You're seeing it too.": genau dann flackert es
    if sc and hasattr(sc, "holo_flackern"): sc.holo_flackern(S, 1.0)


# ---------------------------------------------------------------- NOON: Passanten, Flüstern, Schleife der Reihe nach
def _leute():
    pa = K.modul("passanten"); PA = pa.PA if pa else {}
    return PA if PA.get("L") and not PA.get("aus") else None


def _offen():
    f = _z()["fertig"]; PA = _leute()
    return [k for k in FOLGE if k not in f and (PA or k[0] == "G")]


def _noon(S, z, PR, t):
    if t > 5.1: _naechster(S, z, PR, 500.0, 1400.0)


def _uhr(S, z, PR, t):
    if PR.get("uhr_dialog") is None:
        c = PR.get("carlos_a")
        if not c: return
        p = S["pawn"].get_actor_location(); q = c.get_actor_location()
        if math.hypot(p.x - q.x, p.y - q.y) > 750: _naechster(S, z, PR, 500.0, 1400.0)
        return
    if PR.get("uhr_fertig") is None or z["ruhe"] < PAUSE: return
    if "CARLOS" not in PR.get("hf_reagiert", ()) and not (PR.get("uhr_flacker") is not None and t - PR["uhr_flacker"] > 8.0): return      # erst Rileys Frage
    g = pr.ST.HOLO_GEDANKEN[2]
    if not _gesagt(g): pr.sagen([g]); return
    _naechster(S, z, PR, 900.0, 1e9)                                  # letzte Gelegenheit: auch von weiter weg


def _naechster(S, z, PR, nah, weit):
    r = z["ruhe"]
    if r < PAUSE: return
    p = S["pawn"].get_actor_location()
    for k in _offen():
        if _los(S, z, PR, k, p, nah if r < 2.4 else weit): return
        if r < 2.8: return                                              # kurz warten, dann den nächsten Satz vorziehen


def _los(S, z, PR, k, p, reich):
    ST = pr.ST; fertig = lambda: z["fertig"].add(k)
    if k == "S":
        q = next((q for q in _leute()["L"] if "schleife" in q), None)
        if q is None: z["fertig"].add(k); return False
        if q["schleife"] < 2 or math.hypot(q["x"] - p.x, q["y"] - p.y) > 3000: return False
        _leute()["schl_gesagt"] = True; pr.sagen([ST.SCHLEIFE], fertig=fertig); return True
    n = int(k[1:])
    if k[0] == "G":
        if PR.get("glitch_aus") is not None or n >= len(ST.FLUESTERN): return False
        L = [("STIMME", ST.FLUESTERN[n])]; g = {0: ST.HOLO_GEDANKEN[3], 1: ST.HOLO_GEDANKEN[1]}.get(n)
        if g and not _gesagt(g): L.append(("", g, dict(pause=.5)))
        z["fl"] = (L, fertig); PR["glitch_n"] = 0.0; return True         # prolog löst den Glitch im selben Bild aus
    if n >= len(ST.PASSANTEN): z["fertig"].add(k); return False
    best = None
    for q in _leute()["L"]:
        if "schleife" in q or (q["i"] in z["wer"] and reich < 1e8): continue
        d = math.hypot(q["x"] - p.x, q["y"] - p.y)
        if d < reich and (best is None or d < best[0]): best = (d, q)
    if not best: return False
    z["wer"].add(best[1]["i"]); pr.sagen([("PASSANT", ST.PASSANTEN[n])], fertig=fertig); return True

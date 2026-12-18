# Setzt den Übergang (nachher.py) in spiel/prolog.py und spiel/passanten.py ein. python einbau.py <ordner spiel> ; bricht ab, ohne etwas zu schreiben, wenn eine Stelle nicht genau einmal passt.
import sys, os, ast, shutil
O = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__))
P = [
 ('    except Exception as e: SZ = None; K.log("prolog Sätze laden", repr(e))\n',
  '    except Exception as e: SZ = None; K.log("prolog Sätze laden", repr(e))\n    global NA\n    try: NA = importlib.reload(importlib.import_module("spiel.nachher")); NA.K = K; NA.pr = __import__("sys").modules[__name__]      # 17.12.: freies Spiel in der Smog-Welt\n    except Exception as e: NA = None; K.log("prolog nachher laden", repr(e))\n', 1),
 ('SZ = None  ', 'NA = None                         # nachher-Modul (17.12.): Ausstieg ohne Schnitt, freies Spiel nach dem Prolog\nSZ = None  ', 1),
 ('def beginnen(S, ab="kapsel"):', 'def _schluss(S, sprung=False):\n    """Prologende (17.12., Luca): nahtlos ins freie Spiel in der Smog-Welt statt schwarzer Tafel; ohne nachher.py wie früher"""\n    try:\n        if NA is None or PR.get("phase") in (None, "laden") or not PR.get("lift_o"): raise RuntimeError("nicht bereit")\n        (NA.ueberspringen if sprung else NA.anfang)(S)\n    except Exception as e:\n        K.log("prolog Schluss: alter Weg", repr(e)); PR.pop("offen", None); PR["aus"] = False\n        if sprung: ende(S)\n        else: springe(S, "ende")\n\n\ndef _nachher(S, dt):\n    try: NA.tick(S, dt)\n    except Exception as e:\n        import traceback\n        PR["na_f"] = PR.get("na_f", 0) + 1\n        if PR["na_f"] < 6: K.log("nachher Fehler", traceback.format_exc()[-700:])\n        if PR["na_f"] == 40: K.log("nachher: aufgegeben, Figur frei"); _f(NA.weiter, S)\n\n\ndef beginnen(S, ab="kapsel"):', 1),
 ('    PR["aus"] = False; PR.pop("ausstieg", None); PR["modus"] = "frei"; PR["dialog"] = None\n', '    if NA: _f(NA.aus, S)\n    PR["aus"] = False; PR.pop("ausstieg", None); PR["modus"] = "frei"; PR["dialog"] = None\n', 1),
 ('    elif w_ == "aus" and PR.get("phase") not in (None, "fertig")', '    elif w_ == "aus" and PR.get("offen") and NA: _f(NA.weiter, S)                          # Menü aus der Smog-Welt: bleibt die Smog-Welt\n    elif w_ == "aus" and PR.get("phase") not in (None, "fertig")', 1),
 ('    if PR.get("aus"): return\n    if PR.get("phase") is None:\n', '    if PR.get("offen") and NA: _nachher(S, dt); return\n    if PR.get("aus"): return\n    if PR.get("phase") is None:\n', 1),
 ('    S["ui_sperre"] = PR.get("modus") != "frei" or ph in ("werbung", "ende")\n', '    S["ui_sperre"] = PR.get("modus") != "frei" or ph in ("werbung", "ende")\n    if PR.get("gleiten") and NA: NA.gleiten_tick(S, dt)\n', 1),
 ('if PR["skip_t"] > 1.5: ende(S); return', 'if PR["skip_t"] > 1.5: _schluss(S, True); return', 1),
 ('        k = min(1.0, t / 0.7); k = k * k * (3 - 2 * k)\n', '        if NA and PR.get("ausstieg"):                               # 17.12.: eine Bewegung von der Ich-Sicht in die Schulteransicht\n            NA.luke(t / 0.5)\n            if not NA.hinaus(S, t): return\n            PR["gleiten"] = True; nach = PR.get("luke_nach", "dach"); springe(S, "dach" if nach == "wach_dach" else nach); NA.gleiten_an(S)\n            if nach == "wach_dach": ziel("wach"); PR["phase"] = "wach_dach"; PR["dialog"] = None; setz("Untertitel", ""); stimme_stop("dialog")\n            return\n        k = min(1.0, t / 0.7); k = k * k * (3 - 2 * k)\n', 1),
 ('springe(S, "ende")', '_schluss(S)', 3),
 ('        S["pc"].set_view_target_with_blend(S["pawn"], wb, ', '        if not PR.get("gleiten"): S["pc"].set_view_target_with_blend(S["pawn"], wb, ', 1),
 ('    if not PR.get("weich"): S["pc"].set_view_target_with_blend(S["pawn"], 0.0,', '    if not PR.get("weich") and not PR.get("gleiten"): S["pc"].set_view_target_with_blend(S["pawn"], 0.0,', 1),
]
A = [
 ('            if ph in RAUCH_PHASEN and not PR.get("aus"):\n', '            if (ph in RAUCH_PHASEN and not PR.get("aus")) or PR.get("offen") in ("stadt", "raus"):      # 17.12.: auch im freien Spiel nach dem Prolog\n', 1),
 ('    an = ph in PHASEN and not PR.get("aus")\n', '    an = (ph in PHASEN and not PR.get("aus")) or PR.get("offen") == "noon"\n', 1),
]
aus = {}
for n, L in (("prolog.py", P), ("passanten.py", A)):
    s = open(os.path.join(O, n), encoding="utf-8", newline="").read(); crlf = "\r\n" in s; s = s.replace("\r\n", "\n")
    if "nachher" in s and n == "prolog.py": sys.exit("schon eingebaut")
    for i, (a, b, z) in enumerate(L):
        if n == "prolog.py" and i == 9:                              # die Rückfall-Funktion selbst darf springe("ende") behalten
            k, r = s.split("def tick(S, dt):", 1)
            if r.count(a) != z: sys.exit("%s Stelle %d: %d statt %d" % (n, i, r.count(a), z))
            s = k + "def tick(S, dt):" + r.replace(a, b); continue
        if s.count(a) != z: sys.exit("%s Stelle %d passt nicht: %d statt %d" % (n, i, s.count(a), z))
        s = s.replace(a, b)
    ast.parse(s); aus[n] = s.replace("\n", "\r\n") if crlf else s
for n, s in aus.items():
    open(os.path.join(O, n + ".neu"), "w", encoding="utf-8", newline="").write(s); os.replace(os.path.join(O, n + ".neu"), os.path.join(O, n))
shutil.copy(os.path.join(H, "nachher.py"), os.path.join(O, "nachher.py")); print("eingebaut in", O)

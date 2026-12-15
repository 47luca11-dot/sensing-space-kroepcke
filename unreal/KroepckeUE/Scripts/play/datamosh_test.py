# datamosh_test.py (08.12.): Selbsttest im Spiel ohne Editor (-game) für den schnelleren Sprint und den Datamosh-Modus (Taste Ü).
# Start: UnrealEditor.exe KroepckeUE.uproject /Game/Maps/Kroepcke -game -windowed -ResX=1600 -ResY=1000 (vorher leere Datei Saved/datamosh_test.flag anlegen; spiel/datamosh.py startet dann diesen Test)
# Ablauf: Startmenü wegdrücken, stehen (Bild), 3 s sprinten ohne Datamosh (Bild), Ü, sprinten + drehen mit Datamosh (2 Bilder), Ü, Ende.
# Ausgabe: Saved/datamosh_test.txt (Zeilen mit Tempo, Modus, Effektanteil, Abspieltempo), Bilder per HighResShot (Saved/Screenshots/...).
import unreal, sys, os, time, json
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LOG = os.path.join(PROJ, "Saved", "datamosh_test.txt")
open(LOG, "w", encoding="utf-8").close()
Z = {"t0": None, "spiel_t": None, "fertig": set(), "enter_t": 0.0, "h": None, "start": time.time()}


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")


def zustand(K):
    S = K.S; d = sys.modules.get("spiel.datamosh"); DM = d.DM if d else {}
    v = S["pawn"].get_velocity()
    return dict(hv=round((v.x ** 2 + v.y ** 2) ** 0.5 / 100, 2), modus=S.get("modus"), ausdauer=round(S.get("ausdauer", 0), 2), dm_an=DM.get("modus"),
                dm_a=round(DM.get("a", 0), 2), dm_gewicht=DM.get("gewicht"), anim=round(S.get("anim_rate", 1.0), 2), fps=round(1 / max(1e-4, S.get("_dt", 1)), 1))


def bild(K, name):
    unreal.SystemLibrary.execute_console_command(K.S["welt"], "shot")
    log("BILD", name, json.dumps(zustand(K)))


def einmal(t, name):
    if t >= 0 and name not in Z["fertig"]: Z["fertig"].add(name); return True
    return False


def tick(dt):
    K = sys.modules.get("spiel.kern")
    jetzt = time.time()
    if jetzt - Z["start"] > 540: log("ABBRUCH Zeit"); ende(K); return
    if not K or not K.S or "pawn" not in K.S: return
    S = K.S; T = K.TEST
    if S.get("menue") or S.get("ui_sperre") or ((S.get("hud") or {}).get("phase") not in (None, "spiel")):
        if jetzt - Z["enter_t"] > 2.5: Z["enter_t"] = jetzt; T["einmal"].add("Enter"); log("Enter", S.get("menue"), (S.get("hud") or {}).get("phase"))
        return
    if Z["spiel_t"] is None: Z["spiel_t"] = jetzt + 6.0; log("im Spiel, warte 6 s"); return       # Laden/Streaming abwarten
    t = jetzt - Z["spiel_t"]
    if t < 0: return
    if einmal(t - 0.0, "ruhe"): bild(K, "1_ruhe")
    if 1.0 <= t < 4.6: T["tasten"].update(("W", "LeftShift"))
    if einmal(t - 2.0, "z1"): log("SPRINT ohne", json.dumps(zustand(K)))
    if einmal(t - 4.0, "ohne"): bild(K, "2_sprint_ohne")
    if einmal(t - 4.6, "los1"): T["tasten"].clear()
    if einmal(t - 7.5, "ue"): T["einmal"].add("ü"); log("Taste ü")
    if 8.0 <= t < 13.5: T["tasten"].update(("W", "LeftShift")); T["maus"] = (14.0, 0.0) if t > 11.0 else (0.0, 0.0)
    if einmal(t - 9.0, "z2"): log("SPRINT mit", json.dumps(zustand(K)))
    if einmal(t - 10.5, "mit"): bild(K, "3_sprint_datamosh")
    if einmal(t - 12.5, "dreh"): bild(K, "4_sprint_datamosh_drehen")
    if einmal(t - 13.5, "los2"): T["tasten"].clear(); T["maus"] = (0.0, 0.0)
    if einmal(t - 15.0, "z3"): log("NACH Sprint", json.dumps(zustand(K)))
    if einmal(t - 15.5, "ue2"): T["einmal"].add("ü")
    if einmal(t - 16.5, "aus"): log("AUS", json.dumps(zustand(K)))
    if einmal(t - 18.0, "ende"): ende(K)


def ende(K):
    log("ENDE")
    if Z["h"] is not None: unreal.unregister_slate_post_tick_callback(Z["h"]); Z["h"] = None
    try: unreal.SystemLibrary.execute_console_command(K.S["welt"] if K and K.S else None, "quit")
    except Exception as e: log("quit", e)


def _cb(dt):
    try: tick(dt)
    except Exception as e:
        import traceback; log("FEHLER", traceback.format_exc()[-600:])


Z["h"] = unreal.register_slate_post_tick_callback(_cb)
log("Test installiert")

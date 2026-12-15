# Datamosh-Modus (Taste Ü, 08.12.): beim Sprinten zerläuft das Bild wie ein Video ohne Keyframes – Makroblöcke werden in Laufrichtung
# mitgeschleppt und gestreckt, Farbe blutet hinterher, einzelne Blöcke bleiben hängen, andere springen zurück (wie ein neuer Keyframe).
# Nur beim Sprinten (Shift), Stärke folgt dem Tempo; beim Antritt ein kurzer Stoß. Gehen, Schleichen, Roller, Seil und Geländer bleiben sauber.
# Shader/Assets: GS_Test/Scripts/datamosh_bau.py -> Content/Spiel/Datamosh (MPC_Datamosh, M_PP_Datamosh).
# MPC_Datamosh: V0 (Anteil, Zeit, Frame-dt, Seed), V1 (Schleppzeit s, Streckung, Farbnachlauf, Keyframe-Anteil)
import unreal, math, random
K = None
DM = {}
TASTEN = ("ü", "LeftBracket")            # deutsche Tastatur: Ü; US-Belegung: [ (gleiche Taste)
AB = 2.6                                 # m/s: darunter kein Mosh
HOCH, RUNTER = 0.35, 0.7                 # s zum Ein-/Ausblenden
SCHLEPP = 0.11                           # s: wie weit die Blöcke dem Bild hinterherhängen (Grundwert)


def vorrat(V):
    V["mpc_datamosh"] = unreal.load_asset("/Game/Spiel/Datamosh/MPC_Datamosh")
    V["m_pp_datamosh"] = unreal.load_asset("/Game/Spiel/Datamosh/M_PP_Datamosh")
    import os                                                # Selbsttest nur, wenn Saved/datamosh_test.flag existiert (-game kennt kein -ExecutePythonScript)
    flag = os.path.join(K.PROJ, "Saved", "datamosh_test.flag")
    if os.path.exists(flag):
        os.remove(flag); sp = os.path.join(K.PROJ, "Scripts", "play", "datamosh_test.py")
        exec(open(sp, encoding="utf-8").read(), {"__file__": sp, "__name__": "datamosh_test"})


def start(S):
    modus = DM.get("modus", False)                           # Schalter überlebt einen Neustart der Sitzung
    DM.clear()
    DM.update(ok=bool(K.V.get("mpc_datamosh") and K.V.get("m_pp_datamosh")), modus=modus, a=0.0, stoss=0.0, t=0.0, sprint=False,
              gewicht=None, seed=random.random() * 100)
    if not DM["ok"]: K.log("Datamosh: Assets fehlen"); return
    pp = unreal.GameplayStatics.get_all_actors_of_class(S["welt"], unreal.PostProcessVolume)
    DM["ppv"] = next((v for v in pp if v.unbound), pp[0] if pp else None)
    gewicht(S, 0.0)


def gewicht(S, w):
    v = DM.get("ppv")
    if not v or DM.get("gewicht") == w: return
    st = v.settings; wb = st.weighted_blendables; arr = [b for b in list(wb.array) if not (b.object and b.object.get_name() == "M_PP_Datamosh")]
    if w > 0:
        b = unreal.WeightedBlendable(); b.weight = w; b.object = K.V["m_pp_datamosh"]; arr.append(b)
    wb.array = arr; st.weighted_blendables = wb; v.settings = st; DM["gewicht"] = w
    if w > 0: unreal.SystemLibrary.execute_console_command(S["welt"], "r.CustomDepth 3")    # Figur ausnehmen (unsichtbarer Körper)


def mpc(S, n, v): unreal.MaterialLibrary.set_vector_parameter_value(S["welt"], K.V["mpc_datamosh"], n, unreal.LinearColor(*v))


def tick(S, dt):
    if not DM.get("ok"): return
    if any(K.gedrueckt(k) for k in TASTEN) and not S.get("menue"):
        DM["modus"] = not DM["modus"]
        K.toast("DATAMOSH BEIM SPRINTEN" if DM["modus"] else "DATAMOSH AUS", 1.8)
    v = S["pawn"].get_velocity(); hv = math.hypot(v.x, v.y) / 100
    sprint = (DM["modus"] and not S.get("menue") and not S.get("sonder") and not S.get("ui_sperre")
              and S.get("modus") == "RENNEN" and hv > AB)
    if sprint and not DM["sprint"]: DM["stoss"] = 1.0                  # Antritt: kurzer Stoß, als fiele ein Keyframe weg
    DM["sprint"] = sprint
    vmax = K.P["run"]
    ziel = min(1.0, max(0.0, (hv - AB) / max(0.5, vmax - AB))) ** 0.7 if sprint else 0.0
    DM["a"] += max(-dt / RUNTER, min(dt / HOCH, ziel - DM["a"]))
    DM["stoss"] = max(0.0, DM["stoss"] - dt * 1.5)
    a = DM["a"]
    gewicht(S, 1.0 if a > 0.001 else 0.0)
    if a <= 0.001: return
    DM["t"] += dt
    schlepp = SCHLEPP * (0.75 + 0.25 * min(1.0, hv / vmax)) + 0.16 * DM["stoss"]
    mpc(S, "V0", (a, DM["t"] % 1000.0, max(0.004, dt), DM["seed"]))
    mpc(S, "V1", (schlepp, 0.22, 1.5, 0.06 * (1.0 - DM["stoss"])))


def sitzung_ende():
    m = DM.get("modus", False); DM.clear(); DM["modus"] = m

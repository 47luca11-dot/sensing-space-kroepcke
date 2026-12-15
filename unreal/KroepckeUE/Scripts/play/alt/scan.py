# Scan (F) und Scan-Brille (N): Punktwolke (LiDAR-Actor "SpielPunkte", Material M_PunkteScan über MPC_Scan).
# F: Welle 42 m/s bis 150 m, 10 s im Gedächtnis, Karte wird aufgedeckt, Geländer leuchten.
# N: Brille aufsetzen -> Punktwolke als leuchtendes Overlay über dem realistischen Bild, Bild leicht abgedunkelt.
import unreal, math, time
K = None
SC = {}
HALTEN = 10.0


def vorrat(V):
    eal = unreal.EditorAssetLibrary
    V["mpc_scan"] = eal.load_asset("/Game/Spiel/Punkte/MPC_Scan")


def mpc_s(name, wert):
    unreal.MaterialLibrary.set_scalar_parameter_value(K.S["welt"], K.V["mpc_scan"], name, float(wert))


def mpc_v(name, v):
    unreal.MaterialLibrary.set_vector_parameter_value(K.S["welt"], K.V["mpc_scan"], name, unreal.LinearColor(v.x, v.y, v.z, 0))


def start(S):
    SC.clear(); SC.update(t_scan=999.0, ort=None, brille=0.0, brille_ziel=0.0, letzt=-10.0, boot=0.0, blitz=0.0)
    welt = S["welt"]
    pa = unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielPunkte")
    SC["punkte"] = pa[0] if pa else None
    br = unreal.GameplayStatics.get_all_actors_with_tag(welt, "SpielBrille")
    SC["brillenmodell"] = br[0] if br else None
    pp = unreal.GameplayStatics.get_all_actors_of_class(welt, unreal.PostProcessVolume)
    SC["ppv"] = pp[0] if pp else None
    if SC["ppv"]:
        SC["ev0"] = SC["ppv"].settings.auto_exposure_bias
    mpc_s("ScanZeit", 999.0); mpc_s("Brille", 0.0); mpc_s("Nah", 0.0); mpc_s("Halten", HALTEN)
    sichtbar(False)
    if SC["brillenmodell"]:
        SC["brillenmodell"].set_actor_hidden_in_game(True)


def sichtbar(an):
    if SC.get("punkte") and SC.get("vis") != an:
        SC["punkte"].set_actor_hidden_in_game(not an); SC["vis"] = an


BRILLE_VORN, BRILLE_HOCH = 10.0, 9.0      # Augenpunkt relativ zum Kopf-Bone (cm), am Bild abgeglichen


def kopf_bone(S):
    for b in ("spine_006", "spine.006", "head", "Head", "DEF-spine_006"):
        try:
            if S["mesh"].does_socket_exist(b): return b
        except Exception: pass
    return None


def brille_aufsetzen(S, an):
    m = SC.get("brillenmodell")
    if not m: return
    b = kopf_bone(S)
    if an and b:
        m.detach_from_actor(unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD)
        k = S["mesh"].get_socket_location(b); yaw = S["pawn"].get_actor_rotation().yaw
        f = unreal.Rotator(roll=0, pitch=0, yaw=yaw).get_forward_vector()
        pos = unreal.Vector(k.x + f.x * BRILLE_VORN, k.y + f.y * BRILLE_VORN, k.z + BRILLE_HOCH)
        m.set_actor_location_and_rotation(pos, unreal.Rotator(roll=0, pitch=0, yaw=yaw - 90.0), False, True)
        m.set_actor_scale3d(unreal.Vector(0.01, 0.01, 0.01))
        m.attach_to_component(S["mesh"], b, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                              unreal.AttachmentRule.KEEP_WORLD, False)
    m.set_actor_hidden_in_game(not an)


def tick(S, dt):
    jetzt = time.time()
    p = S["pawn"].get_actor_location()
    mpc_v("Spieler", p)
    # F: Scan
    if K.gedrueckt("F") and SC["t_scan"] > 1.5:
        o = unreal.Vector(p.x, p.y, p.z + 155 - 92)
        SC.update(t_scan=0.0, ort=o, blitz=1.0)
        mpc_v("ScanOrt", o)
        K.toast("SCAN · 10 S IM GEDÄCHTNIS", 2.5)
        for m in K.MODULE:
            if hasattr(m, "scan_aufdecken"):
                try: m.scan_aufdecken(o)
                except Exception as e: K.log("Karte-Scan", e)
        S["scan_bis"] = jetzt + HALTEN
        S["scan_ort"] = o
    SC["t_scan"] += dt
    mpc_s("ScanZeit", SC["t_scan"])
    # N: Brille
    if K.gedrueckt("N"):
        SC["brille_ziel"] = 0.0 if SC["brille_ziel"] > 0.5 else 1.0
        SC["boot"] = 0.0
        brille_aufsetzen(S, SC["brille_ziel"] > 0.5)
        K.toast("SCAN-BRILLE AN" if SC["brille_ziel"] > 0.5 else "SCAN-BRILLE AB", 1.4)
    ziel = SC["brille_ziel"]
    # 0,5 s Aufsetzen, dann 0,55 s einblenden mit digitalem Flackern beim Hochfahren; aus in 0,45 s
    SC["boot"] += dt
    if ziel > 0.5:
        if SC["boot"] > 0.5:
            SC["brille"] = min(1.0, SC["brille"] + dt / 0.55)
        flacker = 1.0 if SC["boot"] > 1.2 else (0.35 + 0.65 * (math.sin(SC["boot"] * 61) > -0.2))
    else:
        SC["brille"] = max(0.0, SC["brille"] - dt / 0.45); flacker = 1.0
    mpc_s("Brille", SC["brille"] * flacker)
    S["brille"] = SC["brille"]
    # Bild unter der Brille etwas dunkler (wie 0,3 im Browser)
    if SC.get("ppv"):
        st = SC["ppv"].settings
        st.override_auto_exposure_bias = True
        st.auto_exposure_bias = SC.get("ev0", 0.0) - 0.55 * SC["brille"]
        SC["ppv"].settings = st
    # Punktwolke nur zeigen, wenn etwas zu sehen ist (spart GPU)
    sichtbar(SC["brille"] > 0.001 or SC["t_scan"] < HALTEN + 0.5)
    # Scan-Blitz auf dem HUD
    hud = S.get("hud", {}).get("w")
    if hud and SC["blitz"] > 0:
        SC["blitz"] = max(0.0, SC["blitz"] - dt * 3.0)
        hud.get_editor_property("Blende").set_color_and_opacity(unreal.LinearColor(0.55, 0.85, 1.0, 0.25 * SC["blitz"]))

# bahn_level.py (10.12.2026): Streaming-Level /Game/Bahn/L_BahnWagen für das Kröpcke-Spiel bauen und beenden.
# Inhalt: die Splat-Scheiben des Wagens (wie bahn_mini.py, Assets aus /Game/Bahn), eine Kamera (Tag BahnKamera) im mittleren
# Türraum, 10 Tunnellampen (Tag BahnLampe, leuchtende Kugeln vor den Fenstern, spiel/bahn.py schiebt sie an den Scheiben vorbei).
# Wagenrahmen (web/assets/bahn/bahn.json): x Länge (vorn -2,72 .. hinten 20,89 m), y oben, z quer (Wände -1,22 / 1,27) -> UE (x, z, y) cm.
# Danach: Content/Bahn nach KroepckeUE/Content/Bahn kopieren (bahn_kopieren.ps1).
import unreal, time, os, sys, json, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\bahn_level_log.txt"; T0 = time.time()
sys.path.insert(0, R + r"\Scripts"); sys.dont_write_bytecode = True
open(LOG, "w").close()


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


M1, D, F0, E1, K = -2.63, 1.495, -3.05, 4.30, 2; P = 2 * (D - M1)
INST = [("F", F0, 1), ("X", M1, 1)]
for j in range(1, K + 1): INST += [("X", 2 * D - M1 + (j - 1) * P, -1), ("X", M1 + j * P, 1)]
INST += [("E", D + K * P, 1), ("F", M1 + E1 + K * P - F0, -1)]
try:
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; DD = os.environ.get("BAHN_DD", "/Game/Bahn"); AT = unreal.AssetToolsHelpers.get_asset_tools()
    MEL = unreal.MaterialEditingLibrary
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ziel = DD + "/L_BahnWagen"
    if eal.does_asset_exist(ziel): eal.delete_asset(ziel)
    les.new_level(ziel)
    J = json.load(open(R + r"\Import\bahn\bahn_gs.json"))
    # Nur das 32k-Quad-Mesh (größere glTF-Importe dauerten > 15 min): Scheiben mit n > 32768 in Teilstücke à 32768 zerlegen, je eigene MI
    # (ST = start + k*32768, NN = Rest). Sortierung der Teilstücke einer Scheibe (außen -> innen): äußere Stücke 2 cm tiefer setzen
    # (Kamera auf 1,62 m liegt darüber -> weiter weg -> zuerst gezeichnet); SZ = Actor-Höhe gleicht die Verschiebung im Shader aus.
    import bahn_mat as BM
    mat = eal.load_asset(DD + "/M_BahnGS"); sm = eal.load_asset(DD + "/Quads/SM_BahnQuads_32k")
    if not mat or not sm: raise RuntimeError("fehlt: M_BahnGS oder SM_BahnQuads_32k in " + DD)
    Q = 32768; mis = {}
    for name, t in J["teile"].items():
        for s in t["scheiben"]:
            nk = (s["n"] + Q - 1) // Q
            for k in range(nk):
                z = 130.0 - 2.0 * (nk - 1 - k)
                mis[(name, s["i"], k)] = (BM.mic("%s/MI32/MI_Bahn_%s_%02d_%d" % (DD, name, s["i"], k), mat,
                                                 dict(ST=s["start"] + k * Q, NN=min(Q, s["n"] - k * Q), SX=s["mitte_cm"], SZ=z)), z)
    log("MIs", len(mis))
    n_act = 0
    for name, base, sg in INST:
        for s in J["teile"][name]["scheiben"]:
            nk = (s["n"] + Q - 1) // Q
            for k in range(nk):
                mi, z = mis[(name, s["i"], k)]
                a = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(base * 100 + sg * s["mitte_cm"], 0, z), unreal.Rotator(0, 0, 0))
                a.set_actor_scale3d(unreal.Vector(sg, 1, 1)); c = a.static_mesh_component; c.set_static_mesh(sm); c.set_material(0, mi)
                c.set_cast_shadow(False); a.set_actor_enable_collision(False)
                for kk, v in (("visible_in_ray_tracing", False), ("affect_distance_field_lighting", False), ("mobility", unreal.ComponentMobility.MOVABLE)):
                    try: c.set_editor_property(kk, v)
                    except Exception: pass
                a.tags = ["BahnSplat"]; a.set_folder_path("Bahn"); n_act += 1
    log("Scheiben", n_act)
    # Kamera: mittlerer Türraum (Einstieg bahn.json 9,745 / 0 / 0,35), Augenhöhe 1,62 m, Blick in Fahrtrichtung (-x, Fahrerstand vorn)
    ka = ell.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(974.5, 35.0, 162.0), unreal.Rotator(0, 0, 180.0))
    cc = ka.camera_component; cc.set_editor_property("field_of_view", 80.0); cc.set_editor_property("constrain_aspect_ratio", False)
    ka.tags = ["BahnKamera"]; ka.set_folder_path("Bahn")
    # Lampenmaterial: unlit, leuchtend warm
    mp = DD + "/M_BahnLampe"
    m = eal.load_asset(mp) if eal.does_asset_exist(mp) else AT.create_asset("M_BahnLampe", DD, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    e = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -400, 0); e.set_editor_property("parameter_name", "Farbe")
    e.set_editor_property("default_value", unreal.LinearColor(40.0, 26.0, 12.0, 1.0)); MEL.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    kugel = unreal.load_asset("/Engine/BasicShapes/Sphere")
    for i in range(10):
        seite = 1 if i % 3 == 0 else -1
        a = ell.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(-400 + i * 300, seite * 245, 120 + (i % 2) * 35), unreal.Rotator(0, 0, 0))
        a.set_actor_scale3d(unreal.Vector(0.5, 0.12, 0.12)); c = a.static_mesh_component; c.set_static_mesh(kugel); c.set_material(0, m)
        c.set_cast_shadow(False); a.set_actor_enable_collision(False)
        try: c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        except Exception: pass
        a.tags = ["BahnLampe"]; a.set_folder_path("Bahn")
    les.save_current_level()
    log("gespeichert", ziel, eal.does_asset_exist(ziel))
except Exception: log("FEHLER", traceback.format_exc())
log("ENDE")
unreal.SystemLibrary.quit_editor()

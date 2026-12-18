# npc_bau.py: baut im Mini-Projekt NPC_Bau alle Splat-Personen (Passanten, Mo, Natalia), prüft mit Aufnahmen und beendet den Editor. Start: ../npc_lauf.ps1
import unreal, os, sys, json, time, math, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal"; Q = r"C:\Users\luca\Claude Code\sensing-space-kroepcke\npc_scans_1612\ue"; LOG = R + r"\NPC_Bau\Saved\npc_log.txt"; SH = R + r"\NPC_Bau\Saved\Shots"; T0 = time.time(); os.makedirs(SH, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, R + r"\NPC_Bau\Scripts"); sys.path.insert(1, R + r"\GS_Test\Scripts"); open(LOG, "w").close()
eal = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary; ell = unreal.EditorLevelLibrary; EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); SUB = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
G = "/Game/Figuren/_Splat/GS2"; Z = "/Game/Figuren/Passanten"; LV = "/Game/Prolog/L_PassantenSplat"; ANZAHL = 44; PERS = [n for n in ("Natalia", "Mo", "Jan", "Leif", "Ida") if os.path.exists(Q + "\\NPC_%s.json" % n)]; ST = dict(i=0, t=0.0, h=None); cams = []


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


def imp(f, n, ziel):
    t = unreal.AssetImportTask()
    for k, v in (("filename", Q + "\\" + f), ("destination_path", ziel), ("destination_name", n), ("automated", True), ("save", True), ("replace_existing", True)): t.set_editor_property(k, v)
    AT.import_asset_tasks([t]); return list(t.get_editor_property("imported_object_paths"))


def tex(n, ziel):
    imp(n + ".exr", n, ziel); t = eal.load_asset(ziel + "/" + n)
    for k, v in (("srgb", False), ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS), ("never_stream", True), ("compression_settings", unreal.TextureCompressionSettings.TC_HDR_F32), ("filter", unreal.TextureFilter.TF_NEAREST)):
        if t.get_editor_property(k) != v: t.set_editor_property(k, v)
    eal.save_loaded_asset(t); log("Textur", n, t.blueprint_get_size_x(), t.blueprint_get_size_y()); return t


def netz(n):
    if n == "SM_NPCQuads_0" and not eal.does_asset_exist(Z + "/" + n): eal.duplicate_asset(G + "/SM_GSQuads", Z + "/" + n)
    if "Schatten" in n and eal.does_asset_exist(Z + "/" + n): eal.delete_asset(Z + "/" + n)      # folgt der Haltung der Person, immer neu
    if not eal.does_asset_exist(Z + "/" + n):
        imp(n + ".glb", n, Z + "/_i_" + n); sm = next(o for o in (eal.load_asset(a.split(".")[0]) for a in eal.list_assets(Z + "/_i_" + n, True)) if isinstance(o, unreal.StaticMesh)); eal.rename_asset(sm.get_path_name().split(".")[0], Z + "/" + n); eal.delete_directory(Z + "/_i_" + n)
    sm = eal.load_asset(Z + "/" + n); ns = sm.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", False); sm.set_editor_property("nanite_settings", ns); bs = SUB.get_lod_build_settings(sm, 0)
    for k, v in (("use_full_precision_u_vs", True), ("remove_degenerates", False), ("recompute_normals", False), ("recompute_tangents", False), ("generate_lightmap_u_vs", False)): bs.set_editor_property(k, v)
    SUB.set_lod_build_settings(sm, 0, bs); 
    if "Quads" in n:                                                # Punktfeld x 0..205, z 0..182 -> Grenzen mittig um die Figur (Sortierung der durchscheinenden Figuren untereinander)
        sm.set_editor_property("positive_bounds_extension", unreal.Vector(0, 100, 30)); sm.set_editor_property("negative_bounds_extension", unreal.Vector(205, 100, 10))
    else: sm.set_editor_property("positive_bounds_extension", unreal.Vector(60, 90, 40)); sm.set_editor_property("negative_bounds_extension", unreal.Vector(60, 90, 30))
    eal.save_loaded_asset(sm); b = sm.get_bounds(); log("Netz", n, "UV", SUB.get_num_uv_channels(sm, 0), "Mitte", b.origin, "Halbmaß", b.box_extent)
    try:
        s = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, 0); ix = list(s[1]); log(" Dreiecke", len(ix) // 3, "Sprünge rückwärts", sum(ix[i] // 4 > ix[i + 3] // 4 for i in range(0, len(ix) - 3, 3)), "Ecke0", s[0][0])
    except Exception as e: log(" Reihenfolge nicht lesbar", e)
    return sm


def mpc(n):
    """Kopie von Mos Parametersammlung: eine frisch angelegte kennt der Shader im selben Lauf noch nicht in voller Länge (array index 194 is out of bounds)"""
    z = G + "/MPC_GS2_" + n
    if not eal.does_asset_exist(z): eal.duplicate_asset(G + "/MPC_GS2_Mo", z)
    return eal.load_asset(z)


def figur(n):
    """Spielfigur-Splat M_GS2_<n> (MPC-Weg wie bisher)"""
    import gs2_mat as GM
    J = json.load(open(Q + "\\GS2_%s.json" % n)); td, to = tex("T_GS2_%s_D" % n, G), tex("T_GS2_%s_O" % n, G); mp = mpc(n); m = GM.bau(G + "/M_GS2_" + n, mp, td, to, eal.load_asset(G + "/T_GS2_LUT"), J["n"], J["zr"]); eal.save_loaded_asset(mp); log("Figur", n, J["n"], J["zr"], m); return m, mp


try:
    import npc_mat as NM
    ziel = os.environ.get("NPC_TEIL", "alles"); LES.new_level("/Game/L_NPC_%d" % int(T0)); SMQ = [netz("SM_NPCQuads_0"), netz("SM_NPCQuads_1"), netz("SM_NPCQuads_2")]; SCH = {n: netz("SM_NPCSchatten_" + n) for n in PERS}; TL = eal.load_asset(G + "/T_GS2_LUT"); MI = {}
    for n in PERS:
        J = json.load(open(Q + "\\NPC_%s.json" % n)); ta = tex("T_NPC_%s_A" % n, Z); T = [(tex("T_NPC_%s_D%d" % (n, l), Z), tex("T_NPC_%s_O%d" % (n, l), Z)) for l in range(3)]; z0 = (("GEH", J["geh"]), ("STEH", J["steh"]))
        if n == PERS[0]: M = NM.splat(Z + "/M_NPC", T[0][0], T[0][1], ta, TL, J["lod"][0]["n"], J["lod"][0]["zr"], J["geh"], J["steh"]); MS = NM.schatten(Z + "/M_NPCSchatten", ta, J["geh"], J["steh"]); log("Materialien", M, MS)
        MI[n] = [NM.instanz(Z + "/MI_NPC_%s_%d" % (n, l), M, (("TD", T[l][0]), ("TO", T[l][1]), ("TA", ta)), z0 + (("NN", J["lod"][l]["n"]), ("ZR", J["lod"][l]["zr"]))) for l in range(3)]; MI[n].append(NM.instanz(Z + "/MI_NPCSchatten_" + n, MS, (("TA", ta),), z0)); MI[n].append(J["skal"]); log("Person", n)
    FIG = {n: figur(n) for n in ("Mo",)}

    def setz(sm, mat, ort, skal, tag, schatten=False):
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, ort); c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(sm); c.set_material(0, mat); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_cast_shadow(schatten); a.set_actor_scale3d(unreal.Vector(skal, skal, skal)); a.tags = [tag]
        for k, v in (("affect_dynamic_indirect_lighting", False), ("affect_distance_field_lighting", False), ("visible_in_ray_tracing", False)): c.set_editor_property(k, v)
        if schatten: c.set_editor_property("render_in_main_pass", False); c.set_editor_property("render_in_depth_pass", False)
        return a, c
    # Level mit allen Passanten (Laufzeit: Scripts/spiel/passanten.py)
    if eal.does_asset_exist(LV): LES.load_level(LV); [EAS.destroy_actor(a) for a in EAS.get_all_level_actors() if any(str(t).startswith("Passant") for t in a.tags)]
    else: LES.new_level(LV)
    for i in range(ANZAHL + 2):                                          # Nr. 44 = Natalia als Riley an der Uhr, Nr. 45 = Jan als Verkäufer im Kiosk (passanten_splat.ROLLEN)
        n = PERS[i % len(PERS)] if i < ANZAHL else ("Natalia", "Jan")[i - ANZAHL]
        for sm, mat, tag, s in ((SMQ[2], MI[n][2], "PassantSplat", False), (SCH[n], MI[n][3], "PassantSchatten", True)):
            a, c = setz(sm, mat, unreal.Vector(i * 150, 0, -60000), MI[n][4], tag, s); a.tags = [tag, "PNr_%02d" % i, "PWer_" + n]; a.set_actor_label("%s_%02d_%s" % (tag, i, n)); a.set_actor_hidden_in_game(True)
    log("LEVEL gespeichert", LES.save_current_level())
    # Prüfaufnahmen: je Person nah/mittel/fern + Schatten, Mo/Natalia als Spielfigur
    LES.new_level("/Game/L_NPCTest_%d" % int(T0)); W = ell.get_editor_world()
    import gs2_mini_grau
except ModuleNotFoundError as e:
    if "gs2_mini_grau" not in str(e): log("FEHLER", traceback.format_exc())
except Exception: log("FEHLER", traceback.format_exc())
try:
    g = AT.create_asset("M_Boden%d" % int(T0), "/Game/Kal", unreal.Material, unreal.MaterialFactoryNew()); c3 = MEL.create_material_expression(g, unreal.MaterialExpressionConstant3Vector, -300, 0); c3.set_editor_property("constant", unreal.LinearColor(.35, .35, .35, 0)); MEL.connect_material_property(c3, "", unreal.MaterialProperty.MP_BASE_COLOR); MEL.recompile_material(g)
    fl = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(600, 0, -50)); fl.static_mesh_component.set_static_mesh(eal.load_asset("/Engine/BasicShapes/Cube")); fl.static_mesh_component.set_material(0, g); fl.set_actor_scale3d(unreal.Vector(60, 60, 1))
    so = EAS.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 500), unreal.Rotator(0, -42, 60)); so.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); so.light_component.set_intensity(8.0)
    sk = EAS.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500)); sk.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); EAS.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    RT = unreal.RenderingLibrary.create_render_target2d(W, 1600, 800, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)

    def kam(name, ort, gier, nick=0.0, fov=30.0):
        ca = EAS.spawn_actor_from_class(unreal.SceneCapture2D, ort, unreal.Rotator(0, nick, gier)); cc = ca.capture_component2d
        for k, v in (("fov_angle", fov), ("texture_target", RT), ("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR), ("capture_every_frame", False), ("capture_on_movement", False)): cc.set_editor_property(k, v)
        cams.append((name, cc))
    for l in range(3):
        for j, n in enumerate(PERS):
            x = j * 170.0; y = -1500.0 * l; o = unreal.Vector(x, y, 0); a, c = setz(SMQ[l], MI[n][l], o, MI[n][4], "t"); b, d = setz(SCH[n], MI[n][3], o, MI[n][4], "t", True)
            for q in (c, d): q.set_custom_primitive_data_vector4(0, unreal.Vector4(float(j * 14 + 6), float(j * 20), 1.0 if l != 1 else 0.0, 0.0 if j % 2 else 1.0)); q.set_custom_primitive_data_vector4(4, unreal.Vector4(1, 1, 1, 1))
        kam("npc_lod%d" % l, unreal.Vector(255, -1500.0 * l + 900, 110), -90, 0, 46)
        kam("npc_lod%d_schraeg" % l, unreal.Vector(-450, -1500.0 * l + 620, 150), -42, -2, 46)
    for j, (n, (m, mp)) in enumerate(FIG.items()): setz(SMQ[0], m, unreal.Vector(3000 + j * 150, 0, 0), 1.0, "t")
    kam("figuren", unreal.Vector(3075, 700, 100), -90, 0, 40); kam("figuren_kopf", unreal.Vector(3075 + 5, 330, 163), -90, 0, 42); log("Szene steht"); ST["t"] = time.time()
except Exception: log("FEHLER", traceback.format_exc())


def tick(dt):
    try:
        if cams and ST["i"] < 2:
            if time.time() - ST["t"] < (60, 60)[ST["i"]]: return
            for n, (m, mp) in FIG.items(): unreal.MaterialLibrary.set_vector_parameter_value(W, mp, "B192", unreal.LinearColor(48 + 6, 0, 1, 500))
            for n, cc in cams:
                cc.capture_scene()
                if ST["i"]: cc.capture_scene(); unreal.RenderingLibrary.export_render_target(W, RT, SH, n + ".png")
            log("Aufnahme", ST["i"]); ST["i"] += 1; return
        unreal.unregister_slate_post_tick_callback(ST["h"]); log("ENDE"); unreal.SystemLibrary.quit_editor()
    except Exception: log("Tick", traceback.format_exc()); cams.clear()


ST["h"] = unreal.register_slate_post_tick_callback(tick)

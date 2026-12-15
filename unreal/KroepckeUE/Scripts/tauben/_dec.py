_TB = (60, 400)
# Unreal: Decals unter den Tauben (Kot, Krümel an Imbiss/Café/Bank, einzelne Federn). Import + Material + Platzieren.
# Outliner-Ordner Tauben_Decals (wird neu gesetzt). Kopfzeile: _TB = (von, bis)  Gruppenindex; von == 0 löscht und baut Material neu.
def _taube_decals(von, bis):
    import unreal, os, json, glob, random, math
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): print("PIE_LAEUFT"); return
    SRC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Tauben"
    at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    NAMEN = ("Kot1", "Kot2", "Kot3", "Kruemel", "Feder1", "Feder2")
    if von == 0:
        for a in eas.get_all_level_actors():
            if str(a.get_folder_path()).startswith("Tauben_Decals"): a.destroy_actor()
        for n in NAMEN:
            t = unreal.AssetImportTask(); t.set_editor_property("filename", os.path.join(SRC, "decals", "T_Decal_%s.png" % n))
            t.set_editor_property("destination_path", "/Game/Tauben/Decals"); t.set_editor_property("automated", True)
            t.set_editor_property("save", True); t.set_editor_property("replace_existing", True); at.import_asset_tasks([t])
        mp = "/Game/Tauben/Decals/M_TaubeDecal"
        if eal.does_asset_exist(mp): m = eal.load_asset(mp); MEL.delete_all_material_expressions(m)
        else: m = at.create_asset("M_TaubeDecal", "/Game/Tauben/Decals", unreal.Material, unreal.MaterialFactoryNew())
        m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        tx = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 0)
        tx.set_editor_property("parameter_name", "Bild"); tx.set_editor_property("texture", eal.load_asset("/Game/Tauben/Decals/T_Decal_Kot1"))
        dk = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, 250); dk.set_editor_property("parameter_name", "Deckkraft"); dk.set_editor_property("default_value", 0.9)
        mu = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 150)
        MEL.connect_material_expressions(tx, "A", mu, "A"); MEL.connect_material_expressions(dk, "", mu, "B")
        MEL.connect_material_property(tx, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(mu, "", unreal.MaterialProperty.MP_OPACITY)
        ro = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -300, 350); ro.set_editor_property("parameter_name", "Rauheit"); ro.set_editor_property("default_value", 0.75)
        MEL.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(m); eal.save_asset(mp)
        for n in NAMEN:
            p = "/Game/Tauben/Decals/MI_Decal_" + n
            mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_Decal_" + n, "/Game/Tauben/Decals", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, m)
            MEL.set_material_instance_texture_parameter_value(mi, "Bild", eal.load_asset("/Game/Tauben/Decals/T_Decal_" + n))
            MEL.set_material_instance_scalar_parameter_value(mi, "Rauheit", 0.45 if n.startswith("Kot") else 0.8)
            MEL.set_material_instance_scalar_parameter_value(mi, "Deckkraft", 0.85 if n.startswith("Kot") else 0.95)
            eal.save_loaded_asset(mi)
    mis = {n: eal.load_asset("/Game/Tauben/Decals/MI_Decal_" + n) for n in NAMEN}
    FUTTER = {"imbiss", "cafe", "baeckerei", "kiosk", "bank", "kroepcke_uhr", "cafe_kroepcke", "aussengastro", "eis"}
    n_ges = 0
    for f in sorted(glob.glob(os.path.join(SRC, "schwaerme", "g*.json"))):
        gi = int(os.path.basename(f)[1:4])
        if gi < von or gi >= bis: continue
        with open(f) as fh: g = json.load(fh)
        if g["n"] < 4: continue
        r = g["raster"]; nx = r["nx"]; st = r["st"]; rnd = random.Random(gi * 17 + 9)
        zell = [k for k in range(nx * nx) if r["ok"][k] and math.hypot(r["x0"] + (k % nx) * st - g["cx"], r["y0"] + (k // nx) * st - g["cy"]) < g["R"]]
        if not zell: continue
        # Zentren der Trupps aus den Plätzen: Decals häufen sich dort, wo die Tauben stehen
        pl = g["plaetze"]
        auftrag = [("Kot", int(g["n"] * 1.1))] + [("Feder", max(1, int(g["n"] * 0.12)))]
        if FUTTER & set(g["art"]): auftrag.append(("Kruemel", rnd.randint(2, 5)))
        for art, anz in auftrag:
            for _ in range(anz):
                if pl and rnd.random() < 0.75:
                    p = rnd.choice(pl); x = p[0] + rnd.gauss(0, 90); y = p[1] + rnd.gauss(0, 90)
                else:
                    k = rnd.choice(zell); x = r["x0"] + (k % nx) * st + rnd.uniform(-st / 2, st / 2); y = r["y0"] + (k // nx) * st + rnd.uniform(-st / 2, st / 2)
                i = int(round((x - r["x0"]) / st)); j = int(round((y - r["y0"]) / st))
                if not (0 <= i < nx and 0 <= j < nx) or not r["ok"][j * nx + i]: continue
                z = r["h"][j * nx + i]
                n = (art + str(rnd.randint(1, 3))) if art == "Kot" else (art + str(rnd.randint(1, 2)) if art == "Feder" else art)
                gr = {"Kot": rnd.uniform(3.5, 8.0), "Feder": rnd.uniform(4.0, 6.5), "Kruemel": rnd.uniform(14, 26)}[art]
                a = eas.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=-90, yaw=rnd.uniform(0, 360)))
                a.set_actor_label("TaubenDecal_%03d_%s" % (gi, n)); a.set_folder_path("Tauben_Decals")
                dc = a.decal
                dc.set_decal_material(mis[n])
                dc.set_editor_property("decal_size", unreal.Vector(12, gr, gr))
                try: dc.set_editor_property("fade_screen_size", 0.003)
                except Exception: pass
                n_ges += 1
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("Decals gesetzt", n_ges)
_taube_decals(*_TB)

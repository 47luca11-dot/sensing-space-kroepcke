# Schritt B (fruehestens 40 s nach A): Meshes pruefen, Nanite (Waren an, Rest aus), Kollision, Glas, Actors setzen, Deckenlichter, Karte speichern.
def _ki_b():
    import unreal, json, os
    KOR = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\korrekturen"
    info = json.load(open(os.path.join(KOR, "citykiosk_innen_info.json"), encoding="utf-8"))
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
    welt = ell.get_editor_world().get_name()
    if welt != "Kroepcke": print("KI FEHLER falsche Karte", welt); return
    d = "/Game/Kroepcke/Korrekturen/citykiosk_innen"
    ms = [m for m in (eal.load_asset(x) for x in eal.list_assets(d, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh)]
    for m in ms:
        e = m.get_bounds().box_extent; o = m.get_bounds().origin; print("KI mesh", m.get_name(), round(o.x), round(o.y), round(o.z), "|", round(e.x), round(e.y), round(e.z), len(m.static_materials))
        if not (5 < max(e.x, e.y, e.z) < 600) or abs(o.x + 4800) > 500 or abs(o.y - 1500) > 500: print("KI FEHLER Grenzen unplausibel - nichts gespeichert"); return
    if len(ms) < 5: print("KI FEHLER Meshes fehlen", len(ms)); return
    gm = None
    if eal.does_asset_exist("/Game/Kroepcke/PBR/M_KroepckeGlas"):
        p = d + "/Materials/MI_GLAS_KI"
        if eal.does_asset_exist(p): gm = eal.load_asset(p)
        else:
            gm = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_GLAS_KI", d + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            gm.set_editor_property("parent", eal.load_asset("/Game/Kroepcke/PBR/M_KroepckeGlas"))
            unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(gm, "Opacity", 0.14); eal.save_loaded_asset(gm)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for m in ms:
        n = m.get_name().lower(); waren = "waren" in n; glas = "glas" in n
        try:
            ns = m.get_editor_property("nanite_settings")
            if bool(ns.get_editor_property("enabled")) != waren:
                ns.set_editor_property("enabled", waren)
                try: sms.set_nanite_settings(m, ns, True)
                except Exception as ex: m.set_editor_property("nanite_settings", ns); print("KI hinweis nanite", ex)
        except Exception as ex: print("KI hinweis nanite2", ex)
        bs = m.get_editor_property("body_setup")
        if bs is not None and not waren and not glas:
            bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); m.set_editor_property("body_setup", bs)
        if glas and gm is not None:
            for i in range(len(m.static_materials)): m.set_material(i, gm)
        eal.save_loaded_asset(m)
    weg = 0
    for a in ell.get_all_level_actors():
        lab = a.get_actor_label()
        if lab.startswith("KOR_citykiosk_innen_") or lab.startswith("KI_Licht_"): a.destroy_actor(); weg += 1
    for i, m in enumerate(ms):          # gleiche Reihenfolge/Namen wie korrekturen_einbauen.py -> dort keine Doppel
        a = ell.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); a.set_actor_label("KOR_citykiosk_innen_%d" % i); a.set_folder_path("Korrekturen")
        n = m.get_name().lower(); c = a.static_mesh_component
        c.set_collision_profile_name("NoCollision" if ("waren" in n or "glas" in n) else "BlockAll")
        if "glas" in n: c.set_cast_shadow(False)
    # Deckenstrahler: 12 Spots nach unten (4 mit Schatten), warmweiss
    L = info["lichter_ue_cm"]
    for i, (x, y, z) in enumerate(L):
        s = ell.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(x, y, z - 4), unreal.Rotator(0, -90, 0)); c = s.spot_light_component
        c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS); c.set_intensity(650.0); c.set_light_color(unreal.LinearColor(1.0, 0.95, 0.88, 1)); c.set_attenuation_radius(520.0)
        c.set_editor_property("outer_cone_angle", 64.0); c.set_editor_property("inner_cone_angle", 30.0); c.set_editor_property("source_radius", 5.0)
        c.set_cast_shadows(i in (1, 5, 6, 10)); s.set_actor_label("KI_Licht_%d" % i); s.set_folder_path("Kiosk_Innen")
    eh = [a.get_actor_label() for a in ell.get_all_level_actors() if a.get_actor_label().startswith("KOR_europahaus_georgstr26_")]
    ok = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("KI gesetzt: entfernt", weg, "Meshes", len(ms), "Lichter", len(L), "Europahaus-Actors", eh, "gespeichert", ok)
_ki_b()

# Schritt B (frueheestens 40 s nach A): Meshes pruefen, Nanite aus, Kollision, Glas, Actors neu setzen, Arkadenlichter, Karte speichern.
def _eh_b():
    import unreal
    eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary
    def meshes(name):
        d = "/Game/Kroepcke/Korrekturen/" + name
        return [m for m in (eal.load_asset(x) for x in eal.list_assets(d, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh)]
    alle = {n: meshes(n) for n in ("europahaus_georgstr26", "karmarschstr4_eg_detail")}
    for n, ms in alle.items():
        for m in ms:
            e = m.get_bounds().box_extent; print("EH mesh", n, m.get_name(), round(e.x), round(e.y), round(e.z), len(m.static_materials))
            if not (20 < max(e.x, e.y, e.z) < 6000): print("EH FEHLER Grenzen unplausibel - nichts gespeichert"); return
    if len(alle["europahaus_georgstr26"]) < 2 or not alle["karmarschstr4_eg_detail"]: print("EH FEHLER Meshes fehlen", {k: len(v) for k, v in alle.items()}); return
    # Glas-Instanz aus dem vorhandenen Glas-Master
    gm = None
    if eal.does_asset_exist("/Game/Kroepcke/PBR/M_KroepckeGlas"):
        p = "/Game/Kroepcke/Korrekturen/europahaus_georgstr26/Materials/MI_GLAS_EH"
        if eal.does_asset_exist(p): gm = eal.load_asset(p)
        else:
            gm = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_GLAS_EH", "/Game/Kroepcke/Korrekturen/europahaus_georgstr26/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            gm.set_editor_property("parent", eal.load_asset("/Game/Kroepcke/PBR/M_KroepckeGlas"))
            unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(gm, "Opacity", 0.30); eal.save_loaded_asset(gm)
    for n, ms in alle.items():
        for m in ms:
            ns = m.get_editor_property("nanite_settings")
            if ns.get_editor_property("enabled"): ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns)
            bs = m.get_editor_property("body_setup")
            if bs is not None:
                bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); m.set_editor_property("body_setup", bs)
            if gm is not None and "glas" in m.get_name().lower():
                for i in range(len(m.static_materials)): m.set_material(i, gm)
            eal.save_loaded_asset(m)
    weg = 0
    for a in ell.get_all_level_actors():
        lab = a.get_actor_label()
        if lab.startswith("KOR_europahaus_georgstr26_") or lab.startswith("KOR_karmarschstr4_eg_detail_") or lab.startswith("ARK_Licht_"): a.destroy_actor(); weg += 1
    for n, ms in alle.items():
        for i, m in enumerate(ms):
            a = ell.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); a.set_actor_label("KOR_%s_%d" % (n, i)); a.set_folder_path("Korrekturen")
            a.static_mesh_component.set_collision_profile_name("BlockAll")
    # Arkadenlichter (neue Lage: Felder von Sued nach Nord an der Karmarschstrasse) + Eistheke Giovanni
    pts = [(-4801, 1854, 372), (-4683, 1496, 372), (-4598, 1129, 372), (-4513, 763, 372), (-4582, 196, 325)]
    for i, (x, y, z) in enumerate(pts):
        L = ell.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(x, y, z), unreal.Rotator(0, -90, 0)); c = L.spot_light_component
        c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS); c.set_intensity(1800.0 if i else 2600.0); c.set_light_color(unreal.LinearColor(1.0, 0.93, 0.82, 1)); c.set_attenuation_radius(900.0)
        c.set_editor_property("outer_cone_angle", 62.0); c.set_editor_property("inner_cone_angle", 25.0); c.set_editor_property("source_radius", 6.0)
        L.set_actor_label("ARK_Licht_%d" % i); L.set_folder_path("Kiosk_Arkade")
    ok = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("EH gesetzt: entfernt", weg, "Lichter", len(pts), "gespeichert", ok)
_eh_b()

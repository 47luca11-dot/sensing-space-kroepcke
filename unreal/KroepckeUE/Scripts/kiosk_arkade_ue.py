# 2.12. Kroepcke-Kiosk-Arkade in der Karte: alten Einsatz city_kiosk_kroepcke entfernen, Punktlichter unter die Arkaden-Downlights.
def _kiosk_arkade():
    import unreal, math
    ell = unreal.EditorLevelLibrary
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    n_weg = 0
    for a in ell.get_all_level_actors():
        lab = a.get_actor_label()
        if lab.startswith("KOR_city_kiosk_kroepcke") or lab.startswith("ARK_Licht_"): a.destroy_actor(); n_weg += 1
    pN = (-43.0, 5.8); t = (-0.228, 0.975); n = (0.975, 0.228)
    pts = [(pN[0] + t[0] * (i + 0.5) * 2.7 - n[0] * 1.5, pN[1] + t[1] * (i + 0.5) * 2.7 - n[1] * 1.5) for i in range(6)]
    pts.append((-48.65 - 0.2 * 1.5, 21.2 - 0.98 * 1.5))
    n_l = 0
    for i, (x, z) in enumerate(pts):
        h = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x * 100, z * 100, 250), unreal.Vector(x * 100, z * 100, -400),
                                                   unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        zb = h.to_tuple()[4].z if h else -66.0
        L = ell.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(x * 100, z * 100, zb + 345), unreal.Rotator(0, -90, 0))
        c = L.spot_light_component
        c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS); c.set_intensity(1800.0); c.set_light_color(unreal.LinearColor(1.0, 0.86, 0.68, 1)); c.set_attenuation_radius(900.0)
        c.set_editor_property("outer_cone_angle", 60.0); c.set_editor_property("inner_cone_angle", 25.0)
        c.set_editor_property("source_radius", 6.0)
        L.set_actor_label("ARK_Licht_%d" % i); L.set_folder_path("Kiosk_Arkade"); n_l += 1
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("Kiosk-Arkade: entfernt", n_weg, "Lichter", n_l)
_kiosk_arkade()

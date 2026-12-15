# Meshes mit Null-Bounds oder 0 Dreiecken in der offenen Karte (samt Teillevels) finden und aus der Quelle neu bauen (synchron), dann speichern.
def _kp(NUR):
    NUR = True      # 3.12. 06:45: nur noch melden, nichts mehr selbst neu einlesen (siehe NACHT_KACHELN); reparieren nur gezielt mit mesh_neu
    import unreal, time
    unreal.SystemLibrary.execute_console_command(None, "Editor.AsyncStaticMeshCompilation 0")
    ell = unreal.EditorLevelLibrary; S = set(); zahl = 0; rep = []; neu = []; nan = []; rest = []; ohne = 0; t0 = time.time(); SE = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    def schlecht(m):
        b = m.get_bounding_box(); d = b.max - b.min
        g = abs(d.x) + abs(d.y) + abs(d.z); t = m.get_num_triangles(0)
        r = m.get_bounds().sphere_radius; e = max(d.x, d.y, d.z) / 2; k = "/Kachel_" in m.get_path_name()
        ok = g < 1e6 and g >= 0.1 and t > 0 and min(d.x, d.y, d.z) >= -0.01 and r >= 0.95 * e and r <= 2 * e + 5 and not (k and t > 5000 and min(d.x, d.y) < 300)   # NaN -> nicht ok
        return not ok
    for a in ell.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor): continue
        m = a.static_mesh_component.static_mesh
        if not m: ohne += 1; print("  KEIN MESH", a.get_actor_label()); continue
        p = m.get_path_name()
        if not p.startswith("/Game/Kroepcke") or p in S: continue
        S.add(p)
        if NUR: zahl += schlecht(m); continue
        ns = m.get_editor_property("nanite_settings")
        if "/Kachel_" in p and ns.get_editor_property("enabled") and m.get_num_triangles(0) > 0: ns.set_editor_property("enabled", False); m.set_editor_property("nanite_settings", ns); nan.append(m)   # Glas-Slots vertragen kein Nanite
        if not schlecht(m): continue
        bs = SE.get_lod_build_settings(m, 0); SE.set_lod_build_settings(m, 0, bs)
        if schlecht(m): m.set_editor_property("light_map_resolution", 65 if m.get_editor_property("light_map_resolution") != 65 else 64)
        if schlecht(m):                    # Quelle leer: aus dem GLB neu einlesen (Verweise bleiben), danach Stufe material erneut
            f = m.get_editor_property("asset_import_data").get_first_filename(); q = p.split(".")[0]; st = "/" + f.replace(chr(92), "/").split("/")[-1].rsplit(".", 1)[0] + "/"
            if f and st in q:
                t = unreal.AssetImportTask(); t.filename = f; t.destination_path = q.split(st)[0]; t.automated = True; t.replace_existing = True; t.save = True
                unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); m = unreal.load_asset(q); neu.append(q.split("/")[-1])
        if schlecht(m): rest.append(p)
        else: rep.append(m)
    if NUR: print("UNFERTIG", zahl, "von", len(S)); return
    rep += [m for m in nan if m not in rep and not schlecht(m)]
    if rep: unreal.EditorLoadingAndSavingUtils.save_packages([m.get_package() for m in rep], False)
    print("KAPUTT geprueft", len(S), "repariert", [m.get_name() for m in rep], "davon neu eingelesen", neu, "Nanite aus", len(nan), "REST", [r.split(".")[0][-60:] for r in rest], "ohne Mesh", ohne, "%.0f s" % (time.time() - t0))
_kp(bool(globals().pop("KP_NUR", False)))

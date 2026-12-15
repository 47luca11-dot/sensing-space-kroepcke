# Dreiecke im Quell-GLB gegen Unreal fuer alle Meshes der offenen Karte (samt Teillevels). Abweichung > 2 % = melden.
def _gv():
    import unreal, json, struct, os
    ell = unreal.EditorLevelLibrary; S = set(); n = 0
    for a in ell.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor): continue
        m = a.static_mesh_component.static_mesh
        if not m or m.get_path_name() in S or "/Kachel_" not in m.get_path_name() and "/Korrekturen" not in m.get_path_name(): continue
        S.add(m.get_path_name()); f = m.get_editor_property("asset_import_data").get_first_filename()
        if not f or not os.path.exists(f): print("  ohne Quelle", m.get_name(), f); continue
        with open(f, "rb") as h:
            h.seek(12); k = struct.unpack("<I", h.read(4))[0]; h.read(4); J = json.loads(h.read(k))
        g = sum(J["accessors"][q["indices"]]["count"] // 3 for x in J["meshes"] for q in x["primitives"] if "indices" in q); t = m.get_num_triangles(0); n += 1
        b = m.get_bounding_box(); P = [J["accessors"][q["attributes"]["POSITION"]] for x in J["meshes"] for q in x["primitives"]]
        gx = max(p["max"][0] for p in P) * 100; gn = min(p["min"][0] for p in P) * 100
        if len(J["meshes"]) == 1 and abs(g - t) > max(30, 0.02 * g) or abs(gx - b.max.x) > 60 or abs(gn - b.min.x) > 60:
            print("  ABWEICHUNG %s GLB %d UE %d  x GLB %.0f..%.0f UE %.0f..%.0f Nanite %s Meshes %d" % (m.get_name(), g, t, gn, gx, b.min.x, b.max.x, m.get_editor_property("nanite_settings").get_editor_property("enabled"), len(J["meshes"])))
    print("GLBVERGLEICH", n)
_gv()

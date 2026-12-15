MN_SICHERN = True
# Beschaedigte Kernmeshes aus dem GLB neu einlesen, OHNE sie danach zu aendern. MN_SICHERN=True sichert erst, wenn die Grenzen stimmen.
def _mn(SICHERN):
    import unreal
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    mp = unreal.load_asset("/Interchange/Pipelines/DefaultGLTFAssetsPipeline").get_editor_property("mesh_pipeline"); mp.set_editor_property("build_nanite", False)
    def gut(m):
        b = m.get_bounding_box(); d = b.max - b.min; r = m.get_bounds().sphere_radius; e = max(d.x, d.y, d.z) / 2
        return d.x + d.y < 1e6 and min(d.x, d.y, d.z) >= -0.01 and e > 1 and 0.95 * e <= r <= 2 * e + 5 and m.get_num_triangles(0) > 0
    L = [("k_172_0", "w1"), ("k_-172_0", "d0"), ("k_-172_0", "w2"), ("k_0_172", "w0")]
    for K, t in L:
        n = "%s_nah_%s" % (K, t); d = "/Game/Kroepcke/Kachel_%s/%s" % (K, t); p = "%s/%s/StaticMeshes/%s" % (d, n, n); m = eal.load_asset(p)
        if SICHERN: print(n, "gut" if gut(m) else "SCHLECHT", unreal.EditorLoadingAndSavingUtils.save_packages([m.get_package()], False) if gut(m) else "nicht gesichert"); continue
        if gut(m): print(n, "schon gut"); continue
        k = unreal.AssetImportTask(); k.filename = unreal.Paths.project_dir() + "Import/%s.glb" % n; k.filename = m.get_editor_property("asset_import_data").get_first_filename() or k.filename
        k.destination_path = d; k.automated = True; k.replace_existing = True; k.save = False; at.import_asset_tasks([k]); m = eal.load_asset(p)
        print(n, "eingelesen, sofort:", "gut" if gut(m) else "noch unfertig", "Nanite", m.get_editor_property("nanite_settings").get_editor_property("enabled"))
_mn(bool(globals().pop("MN_SICHERN", False)))

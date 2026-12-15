NAME='Mo'; FID='bv11'
def _ki():
    import unreal, json, os
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    Q = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Splat\%s_knochen" % FID + r""
    D = "/Game/Figuren/_Splat/%sK" % NAME
    liste = json.load(open(os.path.join(Q, "liste.json")))
    tasks = []
    for name, _ in liste:
        t = unreal.AssetImportTask(); t.set_editor_property("filename", os.path.join(Q, "SMS_%s_%s.glb" % (FID, name)))
        t.set_editor_property("destination_path", D); t.set_editor_property("automated", True); t.set_editor_property("save", False); t.set_editor_property("replace_existing", True)
        tasks.append(t)
    at.import_asset_tasks(tasks)
    m = eal.load_asset("/Game/Figuren/_Splat/M_SplatVC"); ok = 0
    for name, _ in liste:
        p = "%s/SMS_%s_%s/StaticMeshes/SMS_%s_%s" % (D, FID, name, FID, name)
        sm = eal.load_asset(p) if eal.does_asset_exist(p) else None
        if not sm: print("fehlt", p); continue
        ns = sm.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", False); sm.set_editor_property("nanite_settings", ns)
        sm.set_material(0, m); eal.save_loaded_asset(sm); ok += 1
    print("Knochen-Splats importiert", ok)
_ki()

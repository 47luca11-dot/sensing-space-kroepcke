# 09.12. TIB-Baeume Schritt 1: botaniq-Varianten v13..v24 (die restlichen Baeume aus tib_aussen_v17) importieren, Nanite an,
# MIs auf die VORHANDENEN Master M_Baum_Blatt / M_Baum_Rinde (nicht neu bauen, sonst brechen alte MIs + Schnee-Wind). Wiederholbar.
def _tib_import():
    import unreal, os
    eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); mel = unreal.MaterialEditingLibrary
    IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\baeume"
    D = "/Game/Kroepcke/Baeume/Mat"
    MB = unreal.load_asset(D + "/M_Baum_Blatt"); MR = unreal.load_asset(D + "/M_Baum_Rinde")
    n = 0
    for v in range(13, 25):
        dest = "/Game/Kroepcke/Baeume/v%d" % v
        f = os.path.join(IMP, "baum_v%d.glb" % v)
        if not os.path.exists(f): print("fehlt", f); continue
        if not eal.does_directory_exist(dest) or not any(isinstance(eal.load_asset(p), unreal.StaticMesh) for p in eal.list_assets(dest, recursive=True, include_folder=False)):
            t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest
            t.automated = True; t.replace_existing = True; t.save = True; at.import_asset_tasks([t])
        A = [eal.load_asset(p) for p in eal.list_assets(dest, recursive=True, include_folder=False)]
        sm = next(x for x in A if isinstance(x, unreal.StaticMesh)); T = [x for x in A if isinstance(x, unreal.Texture2D)]
        ns = sm.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", True)
            try: ns.set_editor_property("preserve_area", True)
            except Exception: pass
            sm.set_editor_property("nanite_settings", ns)
        def find(*keys):
            for t in T:
                nm = t.get_name().lower()
                if all(k in nm for k in keys): return t
        for i, s in enumerate(sm.static_materials):
            sn = (str(s.material_slot_name) + " " + (s.material_interface.get_name() if s.material_interface else "")).lower()
            art = "leaf" if ("leaf" in sn or "blatt" in sn) else "bark" if "bark" in sn else None
            if not art: print("v%d slot %d unbekannt: %s" % (v, i, sn)); continue
            ci = find(art, "diff") or find(art, "col"); ni = find(art, "norm")
            if ni:
                ni.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); ni.set_editor_property("srgb", False)
                eal.save_loaded_asset(ni)
            todo = [("MI_Baum_v%d_%s_%d" % (v, art, i), 0.0)]
            if art == "bark" and v == 13: todo.append(("MI_Baum_v%d_platane_%d" % (v, i), 1.0))
            for name, pl in todo:
                if eal.does_asset_exist(D + "/" + name): eal.delete_asset(D + "/" + name)
                mi = at.create_asset(name, D, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                mi.set_editor_property("parent", MB if art == "leaf" else MR)
                if ci: mel.set_material_instance_texture_parameter_value(mi, "Farbe", ci)
                if ni: mel.set_material_instance_texture_parameter_value(mi, "Normal", ni)
                if art == "leaf": mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(0.82, 0.9, 0.78, 1))
                if pl:
                    mel.set_material_instance_scalar_parameter_value(mi, "Platane", 1.0)
                    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(0.85, 0.83, 0.75, 1))
                mel.update_material_instance(mi); eal.save_loaded_asset(mi)
                if not pl: sm.set_material(i, mi); n += 1
        eal.save_loaded_asset(sm)
        b = sm.get_bounding_box(); sz = b.max - b.min
        print("v%d" % v, sm.get_name(), "H %.2f B %.2f" % (sz.z, max(sz.x, sz.y) / max(sz.z, 1e-3)), "Slots", len(sm.static_materials))
    print("TIB-Import fertig, MIs", n)
_tib_import()

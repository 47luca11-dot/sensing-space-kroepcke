# Fernstadt: Texturen/Rauheit der gemeinsamen Materialien FERNB_* (fernboden.json) und FERN_* setzen. Nach fern_bau.py, wiederholbar.
def _fm():
    import unreal, json, os
    eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MD = "/Game/Kroepcke/Fern/Mat"; TD = "/Game/Kroepcke/Fern/Tex"
    H = "C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover"; J = json.load(open(H + "/unreal/KroepckeUE/Import/fern/fernboden.json", encoding="utf-8"))["materialien"]
    GLATT = {"FERN_Glas": (0.12, 0.0), "FERN_Laden": (0.2, 0.0), "FERN_Metall": (0.4, 0.6), "FERNB_Wasser": (0.05, 0.0), "FERNB_water": (0.05, 0.0), "FERNB_Schiene": (0.3, 1.0)}
    n = tx = 0; P = set(); ohne = []; fehlt = []
    for p in eal.list_assets(MD, recursive=False, include_folder=False):
        m = eal.load_asset(p); N = m.get_name()
        if not isinstance(m, unreal.MaterialInstanceConstant): ohne.append(N); continue
        T = [str(x) for x in mel.get_texture_parameter_names(m)]; S = [str(x) for x in mel.get_scalar_parameter_names(m)]; V = [str(x) for x in mel.get_vector_parameter_names(m)]
        if not P: print("Parameter", m.parent.get_path_name(), T, S, V)
        P.add(m.parent.get_path_name()); e = J.get(N)
        if e and e["textur"] and "BaseColorTexture" in T:
            f = H + "/" + e["textur"]; tn = os.path.splitext(os.path.basename(f))[0]
            if not os.path.exists(f): fehlt.append(f); continue
            if not eal.does_asset_exist(TD + "/" + tn):
                t = unreal.AssetImportTask(); t.filename = f; t.destination_path = TD; t.destination_name = tn; t.automated = True; t.replace_existing = True; t.save = True; at.import_asset_tasks([t])
            x = eal.load_asset(TD + "/" + tn)
            if x:
                mel.set_material_instance_texture_parameter_value(m, "BaseColorTexture", x)
                mel.set_material_instance_static_switch_parameter_value(m, "bHasBaseColorTexture", True)
                mel.set_material_instance_vector_parameter_value(m, "BaseColorFactor", unreal.LinearColor(1, 1, 1, 1)); tx += 1
        r = next((v for k, v in GLATT.items() if N.startswith(k)), (0.88, 0.0))
        for k, v in (("RoughnessFactor", r[0]), ("MetallicFactor", r[1])):
            if k in S: mel.set_material_instance_scalar_parameter_value(m, k, v)
        mel.update_material_instance(m); eal.save_loaded_asset(m); n += 1
    print("FERNMAT", n, "Texturen", tx, "Eltern", P, "kein MI", ohne[:5], "fehlt", fehlt[:3])
_fm()

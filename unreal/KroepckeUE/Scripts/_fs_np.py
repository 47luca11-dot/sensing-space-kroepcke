NP=True
# Fernstadt: untexturierte gemeinsame Materialinstanzen (FERN_Wand/Dach, FERNB_D_*, Fuellung) an M_KroepckePBR haengen (Weltkoordinaten, vorhandene
# Textursaetze, Grundfarbe bleibt). Aendert nur /Game/Kroepcke/Fern/Mat. Zurueck: Ordnerkopie bei geschlossenem Editor. Nur im kleinen Editor.
def _fs(NURPRUEFEN):
    import unreal, json
    eal = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; H = "C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import"
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name(); assert W != "Kroepcke", "nicht in der Kernkarte"
    P = "/Game/Kroepcke/Fern/M_FernPBR"     # eigene Kopie des Masters mit Nanite-Kennung: Kern-Meshes sind nicht Nanite, M_KroepckePBR bleibt unberuehrt
    if not eal.does_asset_exist(P): eal.duplicate_asset("/Game/Kroepcke/PBR/M_KroepckePBR", P)
    MA = eal.load_asset(P); MA.set_editor_property("used_with_nanite", True); MA.set_editor_property("two_sided", False)
    mel.recompile_material(MA); eal.save_loaded_asset(MA); print("STEIN Karte", W, "Master", P, "Nanite", MA.get_editor_property("used_with_nanite"))
    if NURPRUEFEN: return
    F = json.load(open(H + "/fern/fern.json", encoding="utf-8"))["materialien"]; B = json.load(open(H + "/fern/fernboden.json", encoding="utf-8"))["materialien"]
    #            Satz, Kachel m, Relief, Kontrast, Texturfarbe
    Z = {"FERN_Wand_1": ("plaster_grey_04", 2.4, 1.0, 0.8, 0.1), "FERN_Wand_2": ("plastered_wall", 2.6, 0.9, 1.3, 0.2), "FERN_Wand_3": ("sandstone_blocks_08", 3.0, 1.2, 1.4, 0.3),
         "FERN_Wand_4": ("plastered_wall", 3.1, 0.9, 1.4, 0.2), "FERN_Wand_5": ("yellow_brick", 2.0, 1.3, 1.5, 0.3), "FERN_Wand_6": ("red_brick", 1.4, 1.4, 1.6, 0.3),
         "FERN_Wand_7": ("red_brick", 1.4, 1.4, 1.5, 0.3), "FERN_Wand_8": ("concrete_wall_007", 2.2, 1.0, 1.3, 0.2),
         "FERN_Dach_1": ("gravel_floor_02", 2.0, 1.0, 1.2, 0.2), "FERN_Dach_2": ("bitumen", 12.0, 0.0, 1.2, 0.2), "FERN_Dach_3": ("bitumen", 12.0, 0.0, 1.2, 0.2),
         "FERN_Dach_4": ("roof_slates_02", 3.0, 1.2, 1.4, 0.2), "FERN_Dach_5": ("clay_roof_tiles_02", 2.5, 1.3, 1.5, 0.3), "FERN_Dach_6": ("roof_slates_02", 3.0, 1.2, 1.4, 0.2),
         "FERNB_D_Asphalt": ("asphalt_02", 3.0, 1.0, 1.4, 0.2), "FERNB_D_Dunkel": ("asphalt_04", 4.0, 0.9, 1.4, 0.2), "FERNB_D_Pflaster": ("cobblestone_floor_03", 2.4, 1.4, 1.3, 0.2),
         "FERNB_D_Platten": ("pavement_04", 3.1, 1.2, 1.4, 0.15), "FERNB_D_Stein": ("sandstone_blocks_08", 3.0, 1.2, 1.4, 0.3), "FERNB_stone_grey": ("granite_tile_03", 1.8, 1.0, 1.3, 0.2),
         "FERNB_Fuellung": ("granite_tile", 2.3, 1.2, 1.3, 0.15), "FERNB_D_Gras": ("gravel_floor_02", 2.0, 0.8, 1.2, 0.1)}
    n = 0; fehlt = []
    for N, (satz, km, rel, kon, tf) in Z.items():
        p = "/Game/Kroepcke/Fern/Mat/" + N; D = "/Game/Kroepcke/PBR/%s/T_%s_D" % (satz, satz); R = "/Game/Kroepcke/PBR/%s/T_%s_NR" % (satz, satz)
        if not all(eal.does_asset_exist(x) for x in (p, D, R)): fehlt.append(N); continue
        m = eal.load_asset(p); c = (F.get(N) or B[N]["farbe_linear"]); mean = json.load(open("%s/pbr/%s/pbr.json" % (H, satz), encoding="utf-8", errors="replace")).get("albedo_mittel", [0.2] * 3)
        mel.clear_all_material_instance_parameters(m); mel.set_material_instance_parent(m, MA)
        if n < 2: print('Ueberschreibungen', m.get_editor_property('base_property_overrides'))
        mel.set_material_instance_texture_parameter_value(m, "D", eal.load_asset(D)); mel.set_material_instance_texture_parameter_value(m, "R", eal.load_asset(R))
        mel.set_material_instance_vector_parameter_value(m, "OrigFactor", unreal.LinearColor(*c, 1)); mel.set_material_instance_vector_parameter_value(m, "TexMean", unreal.LinearColor(*mean, 1))
        for k, v in dict(TileCm=km * 100, Relief=rel, Kontrast=kon, TexFarbe=tf, ReplaceK=0, DetailK=0.85, OrigRough=0.9, RoughK=0.7, RoughF=1, RoughO=0, Metallic=0).items():
            mel.set_material_instance_scalar_parameter_value(m, k, float(v))
        mel.update_material_instance(m); eal.save_loaded_asset(m); n += 1
    print("STEIN umgehaengt", n, "fehlt", fehlt)
_fs(bool(globals().pop("NP", False)))

# Unreal: Tauben-Texturen neu einlesen (gleiche Namen, Einstellungen bleiben)
def _taube_texturen():
    import unreal, os
    SRC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Tauben"
    at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary
    for name in ("blau", "dunkel", "hell", "rot", "scheck", "Normal", "Maske"):
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", os.path.join(SRC, "T_Taube_%s.png" % name)); t.set_editor_property("destination_path", "/Game/Tauben/Texturen")
        t.set_editor_property("destination_name", "T_Taube_" + name)
        t.set_editor_property("automated", True); t.set_editor_property("save", False); t.set_editor_property("replace_existing", True)
        at.import_asset_tasks([t])
        tx = eal.load_asset("/Game/Tauben/Texturen/T_Taube_" + name)
        if name == "Normal":
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); tx.set_editor_property("srgb", False)
            tx.set_editor_property("flip_green_channel", True)
        elif name == "Maske":
            tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS); tx.set_editor_property("srgb", False)
        tx.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
        eal.save_loaded_asset(tx)
    print("Texturen neu")
_taube_texturen()

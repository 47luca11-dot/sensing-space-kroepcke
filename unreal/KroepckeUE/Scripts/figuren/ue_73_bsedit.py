import unreal
eal = unreal.EditorAssetLibrary
AES = unreal.get_editor_subsystem(unreal.AssetEditorSubsystem)
bss = [eal.load_asset("/Game/Figuren/%s/BS_%s_Fortbewegung" % (n, n)) for n in ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]]
st = {"i": 0}
def _t(dt):
    st["i"] += 1
    if st["i"] == 1:
        AES.open_editor_for_assets(bss)
    elif st["i"] == 90:
        for b in bss:
            b.modify()
            eal.save_loaded_asset(b, False)
        for b in bss:
            AES.close_all_editors_for_asset(b)
        unreal.unregister_slate_post_tick_callback(unreal._bsedit_h)
        unreal.log("[bsedit] fertig")
unreal._bsedit_h = unreal.register_slate_post_tick_callback(_t)
print("geplant")

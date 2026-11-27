import unreal
eal = unreal.EditorAssetLibrary; BEL = unreal.BlueprintEditorLibrary
for n in ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]:
    d = "/Game/Figuren/" + n
    bs = eal.load_asset(d + "/BS_%s_Fortbewegung" % n)
    sm = [ (s.get_editor_property("animation").get_name() if s.get_editor_property("animation") else None) for s in bs.get_editor_property("sample_data")]
    abp = eal.load_asset(d + "/ABP_" + n); BEL.compile_blueprint(abp)
    dirty = [p for p in eal.list_assets(d, recursive=True, include_folder=False)]
    ok = eal.save_directory(d, only_if_is_dirty=True, recursive=True)
    print(n, "BS", sm, "ABP", abp.get_editor_property("status"), "Assets", len(dirty), "gespeichert", ok)
bp = eal.load_asset("/Game/Figuren/_Basis/BP_FigurSpieler"); BEL.compile_blueprint(bp)
print("BP", bp.get_editor_property("status"), eal.save_directory("/Game/Figuren/_Basis", only_if_is_dirty=True, recursive=True))

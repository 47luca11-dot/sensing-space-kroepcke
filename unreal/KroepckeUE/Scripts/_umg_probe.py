import unreal
T = unreal.get_default_object(unreal.UMGToolSet)
eal = unreal.EditorAssetLibrary
p = "/Game/Spiel/UI/WBP_Probe"
if eal.does_asset_exist(p): wbp = eal.load_asset(p)
else: wbp = T.call_method("CreateWidgetBlueprint", ("/Game/Spiel/UI", "WBP_Probe", unreal.UserWidget))
print("wbp", wbp)
info = T.call_method("AddWidget", (wbp, unreal.CanvasPanel, "Wurzel", None, -1))
print("info", info.export_text()[:600] if hasattr(info, "export_text") else info)
print([m for m in dir(info) if not m.startswith("_")][:20])

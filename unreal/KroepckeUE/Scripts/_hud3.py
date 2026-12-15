import unreal
print(unreal.load_class(None, "/Game/Spiel/UI/BP_SpielHUD.BP_SpielHUD_C"))
print(unreal.EditorAssetLibrary.does_asset_exist("/Game/Spiel/UI/BP_SpielHUD"), unreal.EditorAssetLibrary.load_blueprint_class("/Game/Spiel/UI/BP_SpielHUD"))

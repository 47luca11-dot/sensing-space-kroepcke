import unreal
at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary
tt = unreal.AssetImportTask(); tt.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\brille\ar_brille.glb")
tt.set_editor_property("destination_path", "/Game/Spiel/Brille"); tt.set_editor_property("automated", True); tt.set_editor_property("save", True); tt.set_editor_property("replace_existing", True)
at.import_asset_tasks([tt])
print([p for p in eal.list_assets("/Game/Spiel/Brille", recursive=True)])

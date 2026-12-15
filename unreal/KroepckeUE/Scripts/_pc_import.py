import unreal, time
at = unreal.AssetToolsHelpers.get_asset_tools(); eal = unreal.EditorAssetLibrary
t0 = time.time()
tt = unreal.AssetImportTask(); tt.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\punkte\kroepcke_punkte.las")
tt.set_editor_property("destination_path", "/Game/Spiel/Punkte"); tt.set_editor_property("destination_name", "PC_Kroepcke")
tt.set_editor_property("automated", True); tt.set_editor_property("save", True); tt.set_editor_property("replace_existing", True)
at.import_asset_tasks([tt])
pc = eal.load_asset("/Game/Spiel/Punkte/PC_Kroepcke")
print("importiert %.0fs" % (time.time() - t0), pc, pc.get_editor_property("num_points") if pc and hasattr(pc, "num_points") else "")
try: print("Bounds", pc.get_bounds(False))
except Exception as e: print("bounds", e)
pc.restore_original_coordinates(); pc.refresh_bounds(); unreal.EditorAssetLibrary.save_loaded_asset(pc); print("bounds", pc.get_bounds(True))

import unreal
pc = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/PC_Kroepcke")
print([m for m in dir(pc) if not m.startswith("_") and m not in dir(unreal.Object)])
for k in ("original_coordinates", "location_offset", "num_points"):
    try: print(k, pc.get_editor_property(k))
    except Exception as e: print(k, "x")
try: print("orig", pc.get_original_coordinates() if hasattr(pc, "get_original_coordinates") else "", "numpts", pc.get_num_points() if hasattr(pc, "get_num_points") else "")
except Exception as e: print(e)

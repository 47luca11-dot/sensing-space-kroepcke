import unreal
U = unreal.EditorLoadingAndSavingUtils; print("leer", U.new_blank_map(False).get_name(), "| Karten", [p.get_name() for p in U.get_dirty_map_packages()], "Inhalt", [p.get_name() for p in U.get_dirty_content_packages()])

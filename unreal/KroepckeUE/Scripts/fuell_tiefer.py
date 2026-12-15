# Ringkarte offen: Fuellboden von +4,5 auf -4 cm, sonst schaut er durch Asphalt und Pflaster der Kachel
def _ft():
    import unreal
    n = 0
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if str(a.get_folder_path()) == "Fuellboden":
            l = a.get_actor_location(); a.set_actor_location(unreal.Vector(l.x, l.y, -4.0), False, False); n += 1
    print("FUELL", n, unreal.EditorLevelLibrary.get_editor_world().get_name(), unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
_ft()

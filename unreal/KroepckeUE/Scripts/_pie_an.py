import unreal
L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not L.is_in_play_in_editor(): L.editor_request_begin_play(); print("PIE startet")
else: print("PIE läuft schon")

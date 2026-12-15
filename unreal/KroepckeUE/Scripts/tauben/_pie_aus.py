def _taube_pie_aus():
    import unreal
    L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if L.is_in_play_in_editor(): L.editor_request_end_play(); print("PIE beendet")
_taube_pie_aus()

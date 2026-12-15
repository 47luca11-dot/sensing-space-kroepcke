def _taube_pie_start():
    import unreal, sys
    P = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts"
    if P not in sys.path: sys.path.insert(0, P)
    import importlib, spiel.kern as K
    importlib.reload(K); K.installieren()
    K.TEST["ohne_menue"] = True
    L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not L.is_in_play_in_editor(): L.editor_request_begin_play(); print("PIE startet")
    else: print("PIE laeuft schon")
_taube_pie_start()

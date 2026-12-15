# Haupteditor: PIE starten (Spielkern frisch, Roller-Module neu geladen, ohne Startmenue)
def _roller_pie():
    import unreal, sys, importlib
    P = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts"
    if P not in sys.path: sys.path.insert(0, P)
    import spiel.kern as K, spiel.roller_pose as RP
    importlib.reload(K); importlib.reload(RP); K.installieren(); K.TEST["ohne_menue"] = True
    L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not L.is_in_play_in_editor(): L.editor_request_begin_play(); print("PIE startet")
    else: print("PIE laeuft schon")
_roller_pie()

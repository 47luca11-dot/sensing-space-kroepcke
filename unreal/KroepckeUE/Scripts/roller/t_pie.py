# Mini-Projekt: PIE starten, Spiel-Kern nur mit dem Roller-Modul
import unreal, sys, importlib, os
W = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
if W + r"\Scripts" not in sys.path: sys.path.insert(0, W + r"\Scripts")
import spiel.kern as K; importlib.reload(K); import spiel.roller_pose; importlib.reload(spiel.roller_pose); K.PROJ = W + "\\"
K.installieren(("roller",)); K.TEST["ohne_menue"] = True
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not les.is_in_play_in_editor(): les.editor_request_begin_play()
print([m.__name__ for m in K.MODULE], K.V.get("roller_ro"))

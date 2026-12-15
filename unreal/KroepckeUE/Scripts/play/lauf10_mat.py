# NUR in leerer Karte: Kulissen- und Nässe-Materialien kompilieren und einzeln speichern (keine Actors)
import unreal
_w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if "Kroepcke" in _w.get_path_name(): print("VOLLES LEVEL OFFEN - abgebrochen")
else:
    UI_NUR_MAT = True
    LAUF = ["naesse_mat.py"]      # Kulisse und Wetter sind schon kompiliert und laufen
    exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\play\lauf.py", encoding="utf-8").read())

# NUR in leerer Karte: M_PP_Kulisse neu (Maske laesst Splat-Figuren frei). Sicherung: Saved/backup_0312/M_PP_Kulisse.uasset + kulisse.hlsl
import unreal
_w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if "Kroepcke" in _w.get_path_name(): print("VOLLES LEVEL OFFEN - abgebrochen")
else:
    UI_NUR_MAT = True
    LAUF = ["kulisse_mat.py"]
    exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\play\lauf.py", encoding="utf-8").read())

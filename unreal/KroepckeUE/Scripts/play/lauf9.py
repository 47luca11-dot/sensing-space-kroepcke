# Nach Editor-Neustart: Level-Actors der Kulisse/Nässe nur setzen, wenn sie fehlen (KEIN Level-Speichern per Python –
# das löste am 2.12. 09:43 vermutlich "Aktualisiert Texturstreamingdaten" aus), dann Spiel + Steuerung installieren.
import unreal
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    print("PIE LAEUFT - abgebrochen")
else:
    _w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    _fehlt = lambda t: not unreal.GameplayStatics.get_all_actors_with_tag(_w, t)
    LAUF = (["kulisse_szene.py"] if _fehlt("StartKulisse") else []) + ["naesse_mat.py"] + ["../_spiel_install.py", "steuer.py"]
    print("fehlende Teile:", LAUF)
    exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\play\lauf.py", encoding="utf-8").read())

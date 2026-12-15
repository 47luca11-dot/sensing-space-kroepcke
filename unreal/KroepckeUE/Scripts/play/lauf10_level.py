# Im Kröpcke-Level: Sprites, Widget, Bühnen- und Decal-Actors (nur fehlende), Spiel + Steuerung. Kein Material-Recompile, kein Level-Speichern.
import unreal
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    print("PIE LAEUFT - abgebrochen")
else:
    _w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    _fehlt = lambda t: not unreal.GameplayStatics.get_all_actors_with_tag(_w, t)
    UI_OHNE_MAT = True; UI_NUR = "sprites"; UI_SPRITES = ["st_", "sp_", "pz_", "hud_hint", "hud_tacho"]
    LAUF = ["ui_import.py", "ui_bauen.py"] + (["kulisse_szene.py"] if _fehlt("StartKulisse") else []) + ["../_spiel_install.py", "steuer.py"]
    print("Teile:", LAUF)
    exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\play\lauf.py", encoding="utf-8").read())

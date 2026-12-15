import unreal
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    print("PIE LAEUFT - abgebrochen")
else:
    UI_NUR = "keins"
    LAUF = ["kulisse_mat.py", "kulisse_szene.py", "naesse_mat.py", "wetter_mat.py", "../_spiel_install.py", "steuer.py"]
    exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\play\lauf.py", encoding="utf-8").read())
    print("Level gespeichert", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())

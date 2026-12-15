import unreal
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): print("PIE LAEUFT - abgebrochen")
else:
    LAUF = ["kulisse_szene.py", "../_spiel_install.py", "steuer.py"]
    exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\play\lauf.py", encoding="utf-8").read())

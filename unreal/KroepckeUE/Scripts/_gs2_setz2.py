# Setzt die fehlenden GS2_-Actors der Figuren in FIG in die offene Karte Kroepcke (globals FIG, Vorgabe Luca1, Mo, Carlos). Löscht NICHTS, speichert NICHTS. Steht GS2_Luca1 schon da, passiert nichts.
import unreal
P = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\spiel\bau_splats.py"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == "Kroepcke", "falsche Karte: " + W.get_name()
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), "PIE läuft"
Q = open(P, encoding="utf-8").read(); assert "SM_GSQuads" in Q and "SpielSplat2" in Q and "ERW" in Q and "save_current_level" not in Q, "bau_splats.py ist nicht die neue Fassung"
def liste(): return [(a.get_actor_label(), str(a.get_folder_path()), [str(t) for t in a.tags], a.is_hidden_ed()) for a in eas.get_all_level_actors() if a.get_actor_label().startswith(("GS_", "GS2_", "Splat_")) or "plat" in str(a.get_folder_path())]
vorher = len(eas.get_all_level_actors()); L = liste(); print("neue bau_splats.py: ja | Actors vorher", vorher, "| Splat-Actors:", L)
FIGUREN = globals().get("FIG", ["Luca1", "Mo", "Carlos"]); WEG = []; ERW = 0      # ERW 0: bau_splats.py bricht ab, sobald es etwas löschen würde
NEU = [n for n in FIGUREN if not any(l[0] == "GS2_" + n for l in L)]; print("fehlend:", NEU)
exec(Q)
print("Actors nachher", len(eas.get_all_level_actors()), "erwartet", vorher + len(NEU), "|", [l[0] for l in liste()])

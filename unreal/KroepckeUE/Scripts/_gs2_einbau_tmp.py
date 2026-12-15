SETZEN=True
# Editor-Block „figuren“: alte Splat-Actors auflisten (Saved/gs2_alte_actors.txt), GS2-Actors setzen. Kein Recompile, kein Speichern der Karte.
import unreal, sys, collections
P = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); print("Karte", W.get_path_name())
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), "PIE läuft"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); z = []
for a in eas.get_all_level_actors():
    if str(a.get_folder_path()) in ("Splat_Test", "Spiel_Laufzeit/Splats"): z.append("%s | %s | %s" % (a.get_actor_label(), a.get_class().get_name(), ",".join(str(t) for t in a.tags)))
open(P + r"\Saved\gs2_alte_actors.txt", "w", encoding="utf-8").write("\n".join(z)); print("Splat-Actors vorher", len(z), dict(collections.Counter(q.split(" | ")[2] for q in z)))
print("Karte passt", any(str(t) == "StartFigur0" for a in eas.get_all_level_actors() for t in a.tags))
if SETZEN:
    FIGUREN = ["Luca1"]; WEG = ["Andis"]
    exec(open(P + r"\Scripts\spiel\bau_splats.py", encoding="utf-8").read())

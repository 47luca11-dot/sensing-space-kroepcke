# nimmt genau GS2_Mo und GS2_Carlos (heute 07:46 gesetzt, ungespeichert) wieder heraus; speichert nichts
import unreal
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), "PIE läuft"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); A = eas.get_all_level_actors()
X = [a for a in A if a.get_actor_label() in ("GS2_Mo", "GS2_Carlos") and "SpielSplat2" in [str(t) for t in a.tags]]
print("vorher", len(A), "raus", [a.get_actor_label() for a in X])
if len(X) != 2 or len(A) != 2158: raise RuntimeError("ABBRUCH: Anzahl passt nicht")
for a in X: eas.destroy_actor(a)
print("nachher", len(eas.get_all_level_actors()), "erwartet 2156"); unreal.SystemLibrary.collect_garbage()

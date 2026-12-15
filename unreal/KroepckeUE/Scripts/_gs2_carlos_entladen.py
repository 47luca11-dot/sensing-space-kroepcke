# Carlos-GS2-Pakete im laufenden Editor entladen (vor dem Kopieren neuer uassets aus GS_Test, 9.12.)
import unreal
N = ["/Game/Figuren/_Splat/GS2/" + x for x in ("M_GS2_Carlos", "MPC_GS2_Carlos", "T_GS2_Carlos_D", "T_GS2_Carlos_O")]
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), "PIE läuft"
P = [p for p in (unreal.find_package(n) for n in N) if p]; D = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
print("geladen", [p.get_name() for p in P], "ungespeichert", [n for n in N if n in D])
assert not any(n in D for n in N), "ungespeichert"
print("entladen", unreal.EditorLoadingAndSavingUtils.unload_packages(P) if P else "nichts geladen")

import unreal
N = ["/Game/Figuren/_Splat/GS2/" + x % f for f in ("Mo", "Carlos") for x in ("M_GS2_%s", "MPC_GS2_%s", "T_GS2_%s_D", "T_GS2_%s_O")]
P = [p for p in (unreal.find_package(n) for n in N) if p]; D = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
print("Pakete", len(P), "davon ungespeichert", [n for n in N if n in D])
if not any(n in D for n in N): print("entladen", unreal.EditorLoadingAndSavingUtils.unload_packages(P))

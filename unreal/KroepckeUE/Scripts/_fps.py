import unreal
print("FPS-Delta", round(1/max(unreal.GameplayStatics.get_world_delta_seconds(__import__("sys").modules["spiel.kern"].S["welt"]),1e-4),1))

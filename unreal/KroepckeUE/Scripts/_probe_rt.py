import unreal
k = unreal.Key(); 
try: k.set_editor_property("key_name", "W"); print("Key ok", k)
except Exception as e: print("Key", e)
print([m for m in dir(unreal.PlayerController) if "input" in m.lower()][:30])
print([m for m in dir(unreal.LevelEditorSubsystem) if "play" in m.lower()])
print([m for m in dir(unreal.UnrealEditorSubsystem) if "world" in m.lower()])
print([m for m in dir(unreal.Canvas) if "draw" in m.lower()])

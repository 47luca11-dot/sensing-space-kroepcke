# Speicher entlasten (2.12.): Garbage Collection + Texture-Streaming-Pool begrenzen (keine 8K dauerhaft im Speicher)
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for c in ("r.Streaming.PoolSize 2500", "r.Streaming.LimitPoolSizeToVRAM 1", "r.Streaming.MaxTempMemoryAllowed 256"):
    unreal.SystemLibrary.execute_console_command(w, c)
unreal.SystemLibrary.collect_garbage()
print("SPEICHER entlastet")

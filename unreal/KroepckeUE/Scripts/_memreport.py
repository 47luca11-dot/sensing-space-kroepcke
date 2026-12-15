import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for c in ("r.Streaming.UseMaterialData", "r.Streaming.CheckBuildStatus", "r.Streaming.PoolSize"):
    print(c, unreal.SystemLibrary.get_console_variable_int_value(c))
unreal.SystemLibrary.execute_console_command(w, "memreport -full")
print("MEMREPORT angestossen")

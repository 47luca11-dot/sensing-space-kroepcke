CVS = ["r.Lumen.ScreenProbeGather.ScreenTraces 0", "r.Lumen.Reflections.ScreenTraces 0"]
import unreal
for c in CVS: unreal.SystemLibrary.execute_console_command(None, c)
print("gesetzt", CVS)

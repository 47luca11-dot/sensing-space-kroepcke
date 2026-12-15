CVS = ["r.Lumen.ScreenProbeGather.ScreenTraces 1", "r.Lumen.Reflections.ScreenTraces 1", "r.DistanceFieldAO 0"]
import unreal
for c in CVS: unreal.SystemLibrary.execute_console_command(None, c)
print("gesetzt", CVS)

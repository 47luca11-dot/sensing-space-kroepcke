CVS = ["r.DistanceFieldAO 1", "r.DistanceFieldShadowing 0"]
import unreal
for c in CVS: unreal.SystemLibrary.execute_console_command(None, c)
print("gesetzt", CVS)

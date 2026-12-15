CVS = ["r.DistanceFieldShadowing 1"]
import unreal
for c in CVS: unreal.SystemLibrary.execute_console_command(None, c)
print("gesetzt", CVS)

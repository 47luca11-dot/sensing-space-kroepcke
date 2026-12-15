import spiel.kern as K
v = open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\HoloShots\blick.txt").read().split()
K.S["yaw"] = float(v[0]); K.S["pitch"] = float(v[1])
print("Blick", K.S["yaw"], K.S["pitch"], "Position", K.S.get("pos"))

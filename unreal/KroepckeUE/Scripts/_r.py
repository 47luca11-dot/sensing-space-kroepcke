IDX=3
import unreal, math, spiel.kern as K, spiel.gelaender as G
r = K.V["rails"][IDX]; a, b = r["pts"][0], r["pts"][1]
d = (b[0]-a[0], b[1]-a[1]); L = math.hypot(*d) or 1
p = unreal.Vector(a[0] - d[0]/L*120 + d[1]/L*60, a[1] - d[1]/L*120 - d[0]/L*60, a[2] + 95)
K.S["pawn"].set_actor_location(p, False, True)
K.S["yaw"] = math.degrees(math.atan2(a[1]+d[1]/L*200 - p.y, a[0]+d[0]/L*200 - p.x)); K.S["pitch"] = -25.0
print("Rail", IDX, "Start", a, "Figur", p)

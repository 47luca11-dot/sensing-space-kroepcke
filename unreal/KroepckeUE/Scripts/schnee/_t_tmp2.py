import builtins
builtins._gehen_s = 3.0
builtins._gehen_v = 550.0
import unreal, spiel.kern as K, math, builtins
def _starte(s=getattr(builtins, "_gehen_s", 5.0), v=getattr(builtins, "_gehen_v", 500.0)):
    yaw = math.radians(K.S["yaw"]); d = (math.cos(yaw), math.sin(yaw)); st = {"t": 0.0}
    def _schritt(dt, d=d, v=v, st=st, s=s):
        st["t"] += dt; pw = K.S["pawn"]; p = pw.get_actor_location()
        pw.set_actor_location(unreal.Vector(p.x + d[0] * v * dt, p.y + d[1] * v * dt, p.z), True, False)
        if st["t"] > s: unreal.unregister_slate_post_tick_callback(builtins._gehen_h)
    builtins._gehen_h = unreal.register_slate_post_tick_callback(_schritt)
_starte()
print("gehe", round(K.S["yaw"]))

import unreal, spiel.kern as K, math, builtins
# Testhilfe: Figur ~5 s geradeaus schieben (Remote-Python kann keine echten Tasten halten, wenn das Fenster keinen Fokus hat)
import sys
m = sys.modules["spiel.schnee"]; sn, k_ = m.SN, m.K                       # neues Schnee-Modul in das laufende Modul laden, Zustand behalten
exec(compile(open(m.__file__, encoding="utf-8").read(), m.__file__, "exec"), m.__dict__); m.SN = sn; m.K = k_
st = {"t": 0.0}
yaw = math.radians(K.S["yaw"] + getattr(builtins, "_gehen_dreh", 0.0)); d = (math.cos(yaw), math.sin(yaw))
def _schritt(dt):
    st["t"] += dt; pw = K.S["pawn"]; p = pw.get_actor_location()
    pw.set_actor_location(unreal.Vector(p.x + d[0] * 140 * dt, p.y + d[1] * 140 * dt, p.z), True, False)
    if st["t"] > getattr(builtins, "_gehen_s", 5.0): unreal.unregister_slate_post_tick_callback(builtins._gehen_h)
builtins._gehen_h = unreal.register_slate_post_tick_callback(_schritt)
print("gehe", round(K.S["yaw"]))

s = open("fig_portraet.py", encoding="utf-8").read()
a = 'for name, v, hz, r in'
assert a in s
s = s.replace(a, '''kopf = None
try:
    c.tick_animation(0.0, False); c.refresh_bone_transforms()
    kopf = c.get_socket_location("spine_006")           # Kopf-Kamera zielt auf den echten Kopf in der Pose
except Exception as e: print("Kopf", e)
''' + a, 1)
b = '''    zz = unreal.Vector(p.x, p.y, z + (160 if name == "kopf" else 95))'''
assert b in s
s = s.replace(b, b + '''
    if name == "kopf" and kopf is not None and abs(kopf.z - z) > 50:
        zz = unreal.Vector(kopf.x, kopf.y, kopf.z + 6); pos = unreal.Vector(kopf.x + vv.x * r, kopf.y + vv.y * r, kopf.z + 11)''', 1)
open("fig_portraet.py", "w", encoding="utf-8").write(s)

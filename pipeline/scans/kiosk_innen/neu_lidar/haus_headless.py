# Hausmodell Gottfried (build_gottfried.py) ohne Blender-Oberfläche neu bauen, z. B. nach neuem Innenraum-Grundriss:
#   "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P pipeline/scans/kiosk_innen/neu_lidar/haus_headless.py
# build_gottfried.py setzt die Szene über bpy.context.window (gibt es im Hintergrundmodus nicht) -> hier die Standardszene nehmen.
import os, json
HIER = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HIER, "..", "..", "..", "landmarks", "gottfried", "build_gottfried.py"))
code = open(SRC, encoding="utf-8").read()
alt = "    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)\n    bpy.context.window.scene = sc\n"
assert alt in code, "build() hat sich geändert"
code = code.replace(alt, "    import bpy as _b; sc = _b.context.scene; sc.name = SCENE\n")
ns = {"__name__": "gottfried"}
exec(compile(code, SRC, "exec"), ns)
objs = ns["build"]()
chk = ns["check"](objs)
print("[Gottfried] Objekte", len(objs), "offene Kanten", sum(v["boundary"] for v in chk.values()), flush=True)
print("[Gottfried] Export", ns["export"](objs), flush=True)

# Cycles-Referenzbilder für den Vergleich Spiel <-> Blender (Weg A), gleiche Kameras wie im Spiel.
# Headless:  blender -b --factory-startup -P pipeline/kroepcke_cycles/referenz_render.py -- --job2 [--samples 128] [--nur cafe]
# Eingabe:   data/kroepcke_cycles/referenz_kameras.json (aus dem Spiel: Kamera-Position/-Quaternion/FOV, sunCol, skyUp)
#            data/kroepcke_cycles/kroepcke_bake.blend (Kröpcke-Kachel + Kontext ±130 m mit Original-Materialien)
# Licht in denselben (vorbelichteten) Einheiten wie das Spiel: Sonne = |sunCol| W/m², Farbe sunCol; Himmel = konstante
# Radianz skyUp/π (im Spiel: Lambert = Albedo·E/π). Ansicht AgX, Belichtung log2(1/0,6) (Spiel: agx(c / 0,6)).
# Ausgabe:   screenshots_2026-11-23/wegA_blender_<ansicht>.jpg
import bpy, os, sys, json, math
ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d): return type(d)(argv[argv.index(n) + 1]) if n in argv else d
SAMPLES = arg("--samples", 128); ONLY = arg("--nur", "")
J = json.load(open(os.path.join(ROOT, "data", "kroepcke_cycles", "referenz_kameras.json"), encoding="utf-8"))
# Hilfsfunktionen aus bake_nah.py (Cycles-Setup, Bäume als Schattenwerfer); Kachel = Kröpcke
sys.argv += ["--tile", "kroepcke", "--ctx", "130"]
src = open(os.path.join(ROOT, "pipeline", "kroepcke_cycles", "bake_nah.py"), encoding="utf-8").read().replace("\nmain()", "\n")
exec(compile(src, "bake_nah", "exec"))
bpy.ops.wm.open_mainfile(filepath=tmpf("bake.blend"))
sc = bpy.context.scene
setup_cycles(sc); bake_materials(); add_tree_casters(sc)
pbr_swap([o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("NAH_") or o.name == "KONTEXT")], load_pbr_rules(), relief=True)
for o in bpy.data.objects:
    if o.name.startswith("BAUM_"): o.hide_render = False
# Welt: konstanter Himmel
w = bpy.data.worlds.new("REF_Himmel"); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
bg = nt.nodes.new("ShaderNodeBackground"); out = nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(bg.outputs[0], out.inputs[0])
up = J["skyUp"]; bg.inputs[0].default_value = (up[0] / math.pi, up[1] / math.pi, up[2] / math.pi, 1); bg.inputs[1].default_value = 1.0
sc.world = w
# Sonne
sd = sun_lamp(sc, True); s = bpy.data.objects["NAH_Sonne"]
sc_ = J["sunCol"]; m = max(sc_); s.data.energy = m; s.data.color = (sc_[0] / m, sc_[1] / m, sc_[2] / m)
# Kamera
cam = bpy.data.objects.new("REF_Kamera", bpy.data.cameras.new("REF_Kamera")); sc.collection.objects.link(cam); sc.camera = cam
r = sc.render; r.resolution_x, r.resolution_y = J["res"]; r.resolution_percentage = 100
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 4
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
for v in ("AgX", "Filmic", "Standard"):
    try: sc.view_settings.view_transform = v; break
    except TypeError: pass
try: sc.view_settings.look = "None"
except Exception: pass
sc.view_settings.exposure = math.log2(1 / 0.6); sc.view_settings.gamma = 1
r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92
from mathutils import Matrix, Quaternion
M = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))       # Spiel (x, y, z) -> Blender (x, -z, y)
for name, V in J["views"].items():
    if ONLY and ONLY != name: continue
    p = V["pos"]; q = V["quat"]                       # three.js: (x, y, z, w)
    Rg = Quaternion((q[3], q[0], q[1], q[2])).to_matrix()
    Rb = M @ Rg
    cam.matrix_world = Matrix.Translation((p[0], -p[2], p[1])) @ Rb.to_4x4()
    cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(V["fov"]); cam.data.clip_start = 0.05; cam.data.clip_end = 3000
    r.filepath = os.path.join(ROOT, "screenshots_2026-11-23", f"wegA_blender_{name}.jpg")
    t = time.time(); bpy.ops.render.render(write_still=True)
    log(f"Referenz {name}: {time.time() - t:.0f}s")

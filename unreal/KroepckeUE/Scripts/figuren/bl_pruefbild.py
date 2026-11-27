# Blender headless: Figur posiert (Idle/Walk/Run) von vorn/hinten/links/rechts/oben rendern -> Kontaktbogen
# Aufruf: blender -b <id>_e.blend --python bl_pruefbild.py -- <out.png> <id> [px]
import bpy, sys, os, math, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUTP, ID = argv[0], argv[1]; PX = int(argv[2]) if len(argv) > 2 else 360
sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me_o = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
try: sc.render.engine = 'BLENDER_WORKBENCH'
except TypeError as e: print(e)
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE' if (len(argv) < 6 or argv[5] != 'solid') else 'SINGLE'; sh.show_cavity = False; sh.show_specular_highlight = False
sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new("w")
sh.background_type = 'WORLD' if hasattr(sh, 'background_type') else None
sc.world.color = (0.55, 0.62, 0.7)
sc.render.resolution_x = PX; sc.render.resolution_y = int(PX * 1.6); sc.render.resolution_percentage = 100
cam_d = bpy.data.cameras.new("pc"); cam_d.type = 'ORTHO'; cam_d.ortho_scale = 2.25
cam = bpy.data.objects.new("pc", cam_d); sc.collection.objects.link(cam); sc.camera = cam
ANS = {'vorn': (0, -1, 0.0), 'hinten': (0, 1, 0.0), 'links': (-1, 0, 0.0), 'rechts': (1, 0, 0.0), 'oben': (0.0, -0.35, 1)}
ansichten = {k: ANS[k] for k in (argv[4].split(',') if len(argv) > 4 else ANS)}
clips = [c for c in (argv[3].split(',') if len(argv) > 3 else ['Idle_Breathing', 'Walk', 'Run'])]
bilder = []
for c in clips:
    act = bpy.data.actions.get("%s_%s" % (ID, c))
    if act is None: print("fehlt", c); continue
    arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
    f0, f1 = act.frame_range
    sc.frame_set(int(f0 + (f1 - f0) * 0.3))
    dg = bpy.context.evaluated_depsgraph_get()
    ev = me_o.evaluated_get(dg)
    tm = ev.to_mesh(); import numpy as _np
    _c = _np.empty(len(tm.vertices) * 3, _np.float32); tm.vertices.foreach_get("co", _c); _c = _c.reshape(-1, 3)
    ev.to_mesh_clear()
    _c = _c @ _np.array(ev.matrix_world)[:3, :3].T + _np.array(ev.matrix_world)[:3, 3]
    ctr = mathutils.Vector(((_c[:, 0].min() + _c[:, 0].max()) / 2, (_c[:, 1].min() + _c[:, 1].max()) / 2, (_c[:, 2].min() + _c[:, 2].max()) / 2))
    print("ctr", c, tuple(round(x, 3) for x in ctr), _c.min(0).round(2), _c.max(0).round(2), sc.render.resolution_x, sc.render.resolution_y, cam_d.sensor_fit)
    for nm, d in ansichten.items():
        d = mathutils.Vector(d).normalized()
        sk = (_c[:, 2].max() - _c[:, 2].min()) / 1.8
        if os.environ.get('MITTE_Z'): ctr = mathutils.Vector((ctr.x, ctr.y, _c[:, 2].min() + float(os.environ['MITTE_Z']) * sk))
        cam.location = ctr + d * 6 * sk; cam_d.clip_end = 100 * sk
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y' if nm != 'oben' else 'Y').to_euler()
        cam_d.ortho_scale = float(os.environ.get('ORTHO', '2.25')) * sk
        p = os.path.join(os.path.dirname(OUTP), "_pb_%s_%s.png" % (c, nm))
        sc.render.filepath = p; bpy.ops.render.render(write_still=True); bilder.append((c, nm, p))
# Kontaktbogen: Zeilen = Clips, Spalten = Ansichten
import numpy as np
W, H = sc.render.resolution_x, sc.render.resolution_y
rows = len(clips); cols = len(ansichten)
sheet = np.zeros((rows * H, cols * W, 4), np.float32)
for i, (c, nm, p) in enumerate(bilder):
    im = bpy.data.images.load(p); a = np.array(im.pixels[:], np.float32).reshape(H, W, 4)[::-1]
    r, k = divmod(i, cols); sheet[r * H:(r + 1) * H, k * W:(k + 1) * W] = a
    bpy.data.images.remove(im); os.remove(p)
img = bpy.data.images.new("sheet", cols * W, rows * H); img.pixels.foreach_set(sheet[::-1].ravel())
img.filepath_raw = OUTP; img.file_format = 'PNG'; img.save()
print("FERTIG Prüfbild", OUTP)

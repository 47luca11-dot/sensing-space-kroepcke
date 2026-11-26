# Mantel-"Flügel" entfernen (bv12 Carlos): im Scan (A-Pose) steht die Mantelflanke unter den Armen nach außen. Hängen die Arme,
# wirkt dieser Überstand – besonders schräg von vorn – wie ein Flügel zwischen Arm und Rumpf.
# Je Seite und Höhe wird die natürliche Mantelseite bestimmt (Gerade von der Breite unter der Achsel zur Breite über dem Saum);
# Rumpf-Punkte (nicht am Arm), die seitlich darüber hinausragen, werden auf diese Linie zurückgeschoben – Splats UND Füll-Mesh.
# Kein Splat wird gelöscht: die Flanke behält ihre eigene Scan-Textur, es entsteht kein Loch; Skin bleibt gültig.
#   Blender -b <ordner>/<id>.blend --python fluegel_weg.py -- --id <id> --out <ordner>
import bpy, sys, os, json, struct
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
def arg(n, std=None): return argv[argv.index(n) + 1] if n in argv else std
ID, OUT = arg("--id"), arg("--out")
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import splat_werkzeug as SW
import arm_rumpf as AR_

rig = bpy.data.objects[ID + "_rig"]; game = bpy.data.objects[ID + "_mesh"]; MW = rig.matrix_world
scene = bpy.data.scenes.get("Figur_" + ID) or bpy.context.scene
def bw(n, end="head"):
    b = rig.data.bones[n]; return np.array(MW @ (b.head_local if end == "head" else b.tail_local))
H = max((MW @ b.tail_local).z for b in rig.data.bones); k = H / 1.8
cx = float(bw("spine")[0])

props, a = SW.lesen(os.path.join(OUT, ID + "_splats.ply"))
G = SW.pos(props, a); P = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1); OP = SW.deckkraft(props, a)
J = json.load(open(os.path.join(OUT, ID + "_skin.json")))["joints"]
raw = np.fromfile(os.path.join(OUT, ID + "_skin.bin"), np.uint8).reshape(-1, 8); idx = raw[:, :4].astype(int); wt = raw[:, 4:] / 255.0
armm = np.array([AR_.ist_arm(n) for n in J]); aw = (wt * armm[idx]).sum(1)
rumpf = (aw < 0.5)

Z_OBEN = float(min(bw("upper_arm.L")[2], bw("upper_arm.R")[2])) - 0.10 * k       # unter der Achsel
Z_UNTEN = float(max(bw("hand.L")[2], bw("hand.R")[2])) - 0.10 * k               # unter den Händen: Mantel ohne Arme daneben
rep = dict(z_oben=round(Z_OBEN, 3), z_unten=round(Z_UNTEN, 3))
LINIE = {}
for s, sg in (("L", 1), ("R", -1)):
    lat = sg * (P[:, 0] - cx)
    def breite(z0, z1):
        m = rumpf & (OP > 0.3) & (lat > 0.02) & (P[:, 2] > z0) & (P[:, 2] < z1)
        return float(np.percentile(lat[m], 97))
    w_o = breite(Z_OBEN - 0.03, Z_OBEN + 0.03); w_u = breite(Z_UNTEN - 0.05, Z_UNTEN + 0.03)
    LINIE[s] = (w_o, w_u); rep["linie_" + s] = [round(w_o, 3), round(w_u, 3)]

# Platz für die hängenden Arme: Innenkante der Ärmel in den Steh-/Geh-Posen (Splats per LBS gepost), je Höhe das Minimum,
# abzüglich 1,2 cm Luft. Die Mantelflanke darf nicht weiter nach außen reichen, sonst steckt der Arm im Mantel.
ARM_POSEN = [x for x in arg("--arm_posen", "Idle_Breathing").split(",") if x]   # nur Stehen: sonst klafft im Stand eine Lücke (Boden scheint durch)
LUFT = float(arg("--luft", -0.005))                                  # < 0: Mantel liegt am Ärmel an (keine Lücke)
J_ = list(J); wn = wt / np.maximum(wt.sum(1, keepdims=True), 1e-9); Ph = np.c_[P, np.ones(len(P))]
ZB = np.arange(Z_UNTEN - 0.06, Z_OBEN + 0.06, 0.02); INNEN = {s: np.full(len(ZB), 9.0) for s in "LR"}
rig.animation_data_create(); sc_ = scene
for an in ARM_POSEN:
    act = bpy.data.actions.get(ID + "_" + an)
    if not act: continue
    rig.animation_data.action = act
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    f0, f1 = map(int, act.frame_range)
    for f in np.linspace(f0, f1, 8).astype(int):
        sc_.frame_set(int(f)); bpy.context.view_layer.update()
        Mm = np.stack([np.array(MW @ rig.pose.bones[j].matrix @ rig.data.bones[j].matrix_local.inverted() @ MW.inverted()) for j in J_])
        arm = aw > 0.5
        Q = np.zeros((arm.sum(), 3))
        for c in range(4): Q += wn[arm, c:c + 1] * np.einsum("nij,nj->ni", Mm[idx[arm, c]], Ph[arm])[:, :3]
        for s, sg in (("L", 1), ("R", -1)):
            seite = sg * (Q[:, 0] - cx) > 0.02; latq = sg * (Q[:, 0] - cx)
            bi = np.digitize(Q[seite, 2], ZB) - 1; ok = (bi >= 0) & (bi < len(ZB))
            np.minimum.at(INNEN[s], bi[ok], latq[seite][ok])
rig.animation_data.action = None
for s in "LR":
    v = INNEN[s].copy(); good = v < 8
    if good.sum() >= 3:
        v = np.interp(ZB, ZB[good], v[good]); v = np.array([np.min(v[max(0, i - 1):i + 2]) for i in range(len(v))])
    INNEN[s] = v - LUFT
    rep["arm_innen_" + s] = [round(float(x), 3) for x in INNEN[s][::5]]

def ziel_lat(s, z):
    w_o, w_u = LINIE[s]; t = np.clip((Z_OBEN - z) / max(Z_OBEN - Z_UNTEN, 1e-6), 0, 1)
    gerade = w_o + (w_u - w_o) * t
    if not ARM_POSEN: return gerade
    platz = np.interp(z, ZB, INNEN[s])
    platz = np.where(z > Z_OBEN - 0.08, gerade, platz)                     # an der Achsel/Schulter nicht (dort reicht der Ärmel zur Brust)
    return np.maximum(np.minimum(gerade, platz), gerade - 0.05)            # höchstens 5 cm weiter rein als die gerade Mantellinie

def zurueckschieben(Q, ist_rumpf):
    """Q (n,3) Blender-Welt: seitlichen Überstand der Rumpf-Punkte zwischen Z_UNTEN und Z_OBEN auf die Mantellinie schieben.
    Weicher Übergang oben/unten (5 cm), damit keine Kante entsteht. Rückgabe: neue x-Werte, Maske verschobener Punkte."""
    x = Q[:, 0].copy(); bewegt = np.zeros(len(Q), bool)
    zband = np.clip(np.minimum((Z_OBEN + 0.05 - Q[:, 2]) / 0.05, (Q[:, 2] - (Z_UNTEN - 0.05)) / 0.05), 0, 1)
    for s, sg in (("L", 1), ("R", -1)):
        lat = sg * (Q[:, 0] - cx); zl = ziel_lat(s, Q[:, 2]) + 0.005
        m = ist_rumpf & (lat > zl) & (zband > 0)
        neu = zl + (lat - zl) * (1 - zband)                  # im Band ganz auf die Linie, an den Rändern weich
        x[m] = cx + sg * neu[m]; bewegt |= m
    return x, bewegt

# Splats (glTF x = Blender x)
xs, bs = zurueckschieben(P, rumpf)
a[:, props.index("x")] = xs
# Splat-Größen bleiben unverändert (verkleinerte Splats decken im Spiel nicht mehr -> Boden scheint durch)
SW.schreiben(os.path.join(OUT, ID + "_splats.ply"), props, a)
rep["splats_verschoben"] = int(bs.sum())

# Füll-Mesh
gn = [g.name for g in game.vertex_groups]; armg = {i for i, n in enumerate(gn) if AR_.ist_arm(n)}
V = np.array([game.matrix_world @ v.co for v in game.data.vertices])
awv = np.array([sum(g.weight for g in v.groups if g.group in armg) for v in game.data.vertices])
xv, bv = zurueckschieben(V, awv < 0.5)
Mi = game.matrix_world.inverted()
from mathutils import Vector
for i in np.where(bv)[0]:
    w = V[i].copy(); w[0] = xv[i]; game.data.vertices[int(i)].co = Mi @ Vector(w)
game.data.update(); rep["mesh_verschoben"] = int(bv.sum())

# GLB neu (Animationen bleiben)
for o in scene.objects: o.select_set(o in (game, rig))
bpy.context.view_layer.objects.active = rig
for _a in [x for x in bpy.data.actions if not x.name.startswith(ID + "_")]: bpy.data.actions.remove(_a)
glb = os.path.join(OUT, ID + ".glb")
kw = dict(filepath=glb, use_selection=True, use_active_scene=True, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS',
          export_skins=True, export_force_sampling=True, export_def_bones=False, export_materials='NONE')
try: bpy.ops.export_scene.gltf(**kw, export_vertex_color='ACTIVE')
except TypeError: bpy.ops.export_scene.gltf(**kw, export_colors=True)
g_ = open(glb, "rb").read(); n_ = struct.unpack('<I', g_[12:16])[0]; gj = json.loads(g_[20:20 + n_])
rep["glb_gelenke_gleich"] = [gj['nodes'][i]['name'] for i in gj['skins'][0]['joints']] == J
bpy.ops.wm.save_mainfile()
print("REPORT", json.dumps(rep))

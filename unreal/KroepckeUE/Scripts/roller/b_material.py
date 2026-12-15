# Prozedurale PBR-Materialien mit Gebrauchsspuren + gemeinsamer UV-Atlas + Bilder-UV. Nach a_modell.py im Live-Blender.
import bpy, bmesh, math, json, os
from mathutils import Vector
D = r"C:/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Import/Roller"
OB = [o for o in bpy.data.objects if o.name.startswith('R_')]
LICHT = ('L_FRONT', 'L_RUECK', 'L_BLINKL', 'L_BLINKR', 'L_STATUS', 'DISPLAY')      # eigene UE-Materialien, nicht gebacken

# ---------- Bilder-UV (Kennzeichen, QR, Display)
for o in OB:
    me = o.data
    if 'BILD' not in me.uv_layers: me.uv_layers.new(name='BILD')
    ul = me.uv_layers['BILD'].data
    for mn in ('SCHILD', 'AUFKL', 'DISPLAY'):
        idx = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == mn]
        if not idx: continue
        ps = [p for p in me.polygons if p.material_index in idx]
        if not ps: continue
        n = max(ps, key=lambda p: p.area); N = n.normal.copy()
        if mn != 'SCHILD' and N.z < 0: N = -N
        if mn == 'SCHILD' and N.x > 0: N = -N
        R = Vector((0, -1, 0)); R = (R - N * R.dot(N)).normalized(); U = N.cross(R)
        pts = [me.vertices[v].co for p in ps for v in p.vertices]
        a0, a1 = min(p.dot(R) for p in pts), max(p.dot(R) for p in pts); b0, b1 = min(p.dot(U) for p in pts), max(p.dot(U) for p in pts)
        for p in ps:
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co; ul[li].uv = ((c.dot(R) - a0) / (a1 - a0), (c.dot(U) - b0) / (b1 - b0))
        print(mn, o.name, round(a1 - a0, 4), round(b1 - b0, 4))

# ---------- Atlas
for o in OB:
    me = o.data
    if 'ATLAS' not in me.uv_layers: me.uv_layers.new(name='ATLAS')
    me.uv_layers.active = me.uv_layers['ATLAS']; me.uv_layers['ATLAS'].active_render = True
bpy.ops.object.mode_set(mode='OBJECT') if bpy.context.mode != 'OBJECT' else None
bpy.ops.object.select_all(action='DESELECT')
for o in OB: o.select_set(True)
bpy.context.view_layer.objects.active = OB[0]
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0012, area_weight=0.3, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(rotate=True, margin=0.0012)
bpy.ops.object.mode_set(mode='OBJECT')

# ---------- Materialien
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
class B:
    def __init__(s, m):
        s.nt = m.node_tree; s.nt.nodes.clear(); s.out = N(s.nt, 'ShaderNodeOutputMaterial'); s.p = N(s.nt, 'ShaderNodeBsdfPrincipled'); s.l(s.p.outputs[0], s.out.inputs[0])
        s.geo = N(s.nt, 'ShaderNodeNewGeometry'); s.co = s.geo.outputs['Position']
    def l(s, a, b): s.nt.links.new(a, b)
    def v(s, x, sock):
        if hasattr(x, 'links'): s.l(x, sock)
        elif isinstance(x, (tuple, list)): sock.default_value = (*x, 1) if len(x) == 3 and len(sock.default_value) == 4 else x
        else: sock.default_value = x
    def m(s, op, a, b=0.0, c=None, clamp=False):
        n = N(s.nt, 'ShaderNodeMath', operation=op, use_clamp=clamp); s.v(a, n.inputs[0]); s.v(b, n.inputs[1])
        if c is not None: s.v(c, n.inputs[2])
        return n.outputs[0]
    def mix(s, f, a, b):
        n = N(s.nt, 'ShaderNodeMix', data_type='RGBA'); n.clamp_factor = True
        ins = [i for i in n.inputs if i.type == 'RGBA']; s.v(f, n.inputs[0]); s.v(a, ins[0]); s.v(b, ins[1]); return next(o for o in n.outputs if o.type == 'RGBA')
    def mf(s, f, a, b): return s.m('ADD', a, s.m('MULTIPLY', f, s.m('SUBTRACT', b, a)))
    def noise(s, sc, det=4, rough=.6, stretch=None, dist=0.0):
        n = N(s.nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist
        if stretch:
            mp = N(s.nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; s.l(s.co, mp.inputs[0]); s.l(mp.outputs[0], n.inputs['Vector'])
        else: s.l(s.co, n.inputs['Vector'])
        return n.outputs[0]
    def stufe(s, x, a, b): return s.m('DIVIDE', s.m('SUBTRACT', x, a), b - a, clamp=True)
    def kante(s, r=.0025):
        b = N(s.nt, 'ShaderNodeBevel'); b.samples = 6; b.inputs['Radius'].default_value = r
        d = N(s.nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); s.l(b.outputs[0], d.inputs[0]); s.l(s.geo.outputs['True Normal'], d.inputs[1]); return s.stufe(d.outputs['Value'], .995, .86)
    def ao(s, d=.03):
        a = N(s.nt, 'ShaderNodeAmbientOcclusion'); a.samples = 8; a.inputs['Distance'].default_value = d; return a.outputs['AO']
    def hoehe(s): x = N(s.nt, 'ShaderNodeSeparateXYZ'); s.l(s.co, x.inputs[0]); return x.outputs[2]
    def bump(s, h, st=.5, di=.0006, nor=None):
        b = N(s.nt, 'ShaderNodeBump'); b.inputs['Strength'].default_value = st; b.inputs['Distance'].default_value = di; s.v(h, b.inputs['Height'])
        if nor: s.l(nor, b.inputs['Normal'])
        return b.outputs[0]
    def fertig(s, col, ro, me=0.0, nor=None, schmutz=1.0):
        """Schmutz: Staub in Fugen (AO) + Strassenschmutz nach unten zunehmend, dann Ausgaenge benennen"""
        fuge = s.stufe(s.ao(.018), .80, .30); fl = s.stufe(s.noise(7, 6, .65), .38, .70); fein = s.noise(90, 5, .7)
        unten = s.stufe(s.hoehe(), .33, .03); spritz = s.stufe(s.noise(260, 2, .5), .66, .74)
        dk = s.m('MULTIPLY', s.m('MAXIMUM', s.m('MULTIPLY', fuge, .62), s.m('MAXIMUM', s.m('MULTIPLY', s.m('MULTIPLY', unten, fl), .50), s.m('MULTIPLY', s.m('MULTIPLY', unten, spritz), .55))), s.m('MULTIPLY', s.mf(fein, .55, 1.25), schmutz), clamp=True)
        c = s.mix(dk, col, (.105, .092, .076)); r = s.mf(dk, ro, .88); mt = s.m('MULTIPLY', me, s.m('SUBTRACT', 1.0, dk)) if (hasattr(me, 'links') or me) else 0.0
        s.v(c, s.p.inputs['Base Color']); s.v(r, s.p.inputs['Roughness']); s.v(mt, s.p.inputs['Metallic'])
        if nor: s.l(nor, s.p.inputs['Normal'])
def M(n): return B(bpy.data.materials[n])

b = M('GRUEN')                                  # Pulverlack: Orangenhaut, Kratzer bis Grundierung/Alu, Steinschlag
kr = b.stufe(b.noise(42, 3, .55, (1, 5, .6), .6), .70, .735); kr2 = b.stufe(b.noise(38, 3, .55, (6, 1, .35), .9), .715, .745); gebiet = b.stufe(b.noise(3.1, 3, .6), .46, .66)
chip = b.stufe(b.noise(330, 2, .5), .735, .755); ka = b.m('MULTIPLY', b.kante(.0022), b.stufe(b.noise(60, 5, .75), .46, .60)); tief = b.m('MAXIMUM', ka, b.m('MULTIPLY', chip, b.stufe(b.hoehe(), .75, .15)), clamp=True)
leicht = b.m('MULTIPLY', b.m('MAXIMUM', kr, kr2), gebiet, clamp=True); ton = b.noise(2.2, 4, .6)
c = b.mix(b.m('MULTIPLY', ton, .35), (.026, .262, .060), (.044, .300, .085)); c = b.mix(b.m('MULTIPLY', leicht, .42), c, (.20, .44, .24)); c = b.mix(tief, c, (.30, .30, .29))
b.fertig(c, b.mf(tief, b.mf(leicht, b.mf(b.noise(18, 5, .7), .22, .46), .58), .5), b.m('MULTIPLY', tief, .75), b.bump(b.m('SUBTRACT', b.m('MULTIPLY', b.noise(700, 2), .05), b.m('ADD', b.m('MULTIPLY', tief, .8), b.m('MULTIPLY', leicht, .16))), .55, .0003))
b = M('KUNST')                                  # genarbter Kunststoff, ausgebleicht, hell abgestossene Kanten
ka = b.m('MULTIPLY', b.kante(.0028), b.stufe(b.noise(45, 5, .75), .42, .60)); kr = b.m('MULTIPLY', b.stufe(b.noise(40, 3, .55, (1.2, 4, .8), .8), .69, .73), b.stufe(b.noise(4, 3, .6), .45, .62), clamp=True)
c = b.mix(b.noise(3.5, 5, .65), (.0125, .013, .0145), (.026, .0265, .0275)); c = b.mix(b.m('MULTIPLY', b.m('MAXIMUM', ka, kr), .55), c, (.085, .085, .085))
b.fertig(c, b.mf(b.noise(14, 5, .7), .44, .64), 0.0, b.bump(b.m('SUBTRACT', b.m('MULTIPLY', b.noise(1500, 2, .5), .6), b.m('MULTIPLY', b.m('MAXIMUM', ka, kr), .5)), .35, .00022), 1.0)
b = M('GLANZ')                                  # schwarz lackiertes Alu
ka = b.m('MULTIPLY', b.kante(.0018), b.stufe(b.noise(70, 5, .75), .47, .60)); kr = b.m('MULTIPLY', b.stufe(b.noise(55, 3, .55, (1, 3.5, 1), .7), .70, .73), b.stufe(b.noise(5, 3, .6), .44, .62), clamp=True)
c = b.mix(b.m('MULTIPLY', kr, .5), (.011, .0112, .012), (.07, .07, .07)); c = b.mix(ka, c, (.26, .26, .26))
b.fertig(c, b.mf(kr, b.mf(b.noise(20, 5, .7), .16, .36), .55), b.m('MULTIPLY', ka, .8), b.bump(b.m('SUBTRACT', 0.0, b.m('MAXIMUM', ka, b.m('MULTIPLY', kr, .3))), .4, .0002), .9)
b = M('GUMMI')                                  # Reifen: Profil ueber UV, Laufflaeche grau abgefahren
uv = N(b.nt, 'ShaderNodeUVMap', uv_map='PROFIL'); mp = N(b.nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (20, 1, 1); b.l(uv.outputs[0], mp.inputs[0])
tx = N(b.nt, 'ShaderNodeTexImage', interpolation='Cubic'); tx.image = bpy.data.images.load(D + '/t_profil.png', check_existing=True); tx.image.colorspace_settings.name = 'Non-Color'; b.l(mp.outputs[0], tx.inputs[0])
sx = N(b.nt, 'ShaderNodeSeparateXYZ'); b.l(uv.outputs[0], sx.inputs[0]); lauf = b.stufe(b.m('ABSOLUTE', b.m('SUBTRACT', sx.outputs[1], .5)), .30, .20); h = tx.outputs[0]
c = b.mix(b.m('MULTIPLY', b.m('MULTIPLY', lauf, h), b.mf(b.noise(30, 5, .7), .5, 1.0)), (.0145, .0143, .014), (.056, .053, .050)); c = b.mix(b.stufe(h, .7, .1), c, (.030, .027, .023))
b.fertig(c, b.mf(b.noise(40, 4), .72, .92), 0.0, b.bump(b.m('ADD', h, b.m('MULTIPLY', b.noise(900, 3, .6), .05)), 1.0, .0030), .55)
b = M('GRIFF'); b.fertig(b.mix(b.noise(30, 5, .7), (.012, .012, .0125), (.030, .029, .029)), b.mf(b.noise(12, 4), .58, .86), 0.0, b.bump(b.noise(1200, 2), .25, .0002), .5)
b = M('MATTE')                                  # Trittmatte: versetzte Riffelstege + Koernung, mittig blank getreten
x = N(b.nt, 'ShaderNodeSeparateXYZ'); b.l(b.co, x.inputs[0]); X, Y = x.outputs[0], x.outputs[1]
def welle(a, f): return b.m('SINE', b.m('MULTIPLY', a, f * 2 * math.pi))
u1 = b.m('ADD', X, Y); u2 = b.m('SUBTRACT', X, Y); schach = b.stufe(b.m('MULTIPLY', welle(u1, 35), welle(u2, 35)), -.03, .03)
s1 = b.m('MULTIPLY', b.stufe(welle(u1, 70), .25, .65), b.stufe(b.m('ABSOLUTE', welle(u2, 35)), .30, .50)); s2 = b.m('MULTIPLY', b.stufe(welle(u2, 70), .25, .65), b.stufe(b.m('ABSOLUTE', welle(u1, 35)), .30, .50))
steg = b.mf(schach, s1, s2); tritt = b.m('MULTIPLY', b.stufe(b.m('ABSOLUTE', Y), .085, .03), b.stufe(b.noise(6, 5, .7), .35, .62))
c = b.mix(b.m('MULTIPLY', b.m('MULTIPLY', steg, tritt), .8), (.0135, .0135, .0138), (.062, .060, .057)); c = b.mix(b.m('MULTIPLY', b.m('SUBTRACT', 1.0, steg), b.mf(b.noise(9, 5, .7), .1, .75)), c, (.062, .055, .046))
b.fertig(c, b.mf(steg, .93, b.mf(tritt, .82, .55)), 0.0, b.bump(b.m('ADD', steg, b.m('MULTIPLY', b.noise(1400, 2), .12)), .9, .0011), .6)
b = M('ALU'); b.fertig(b.mix(b.noise(40, 5, .7), (.42, .42, .42), (.60, .60, .61)), b.mf(b.noise(60, 4), .22, .45), 1.0, None, .7)
b = M('STAHL'); ro = b.stufe(b.noise(55, 6, .75), .58, .70); b.fertig(b.mix(b.m('MULTIPLY', ro, b.mf(b.ao(.02), .85, .25)), b.mix(b.noise(30, 4), (.055, .055, .058), (.10, .10, .105)), (.13, .055, .022)), b.mf(ro, .42, .8), b.m('SUBTRACT', .85, b.m('MULTIPLY', ro, .6)), b.bump(b.noise(600, 3), .25, .0002), .9)
b = M('KABEL'); b.fertig((.0115, .0115, .012), .55, 0.0, None, .7)
b = M('SCHRIFT'); w = b.stufe(b.noise(170, 4, .7), .63, .70); b.fertig(b.mix(b.m('MULTIPLY', w, .75), (.74, .75, .74), (.05, .25, .08)), .42, 0.0, None, .8)
for n, f, r in (('SCHILD', 't_schild.png', .38), ('AUFKL', 't_qr.png', .42)):
    b = M(n); uv = N(b.nt, 'ShaderNodeUVMap', uv_map='BILD'); tx = N(b.nt, 'ShaderNodeTexImage'); tx.image = bpy.data.images.load(D + '/' + f, check_existing=True); b.l(uv.outputs[0], tx.inputs[0])
    b.fertig(b.mix(b.m('MULTIPLY', b.noise(25, 5, .7), .22), tx.outputs[0], (.30, .28, .24)), r, 0.0, None, .7)
for n, c in (('L_REFL', (.62, .085, .006)), ('L_REFW', (.62, .62, .62))):
    b = M(n); vo = N(b.nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = 420; b.l(b.co, vo.inputs['Vector'])
    b.fertig(b.mix(b.stufe(vo.outputs['Distance'], .0, .25), tuple(x * .55 for x in c), c), .16, 0.0, None, .6)

# ---------- Backbilder
def bild(n, c, sz=4096, farbe=False):
    im = bpy.data.images.get(n) or bpy.data.images.new(n, sz, sz, alpha=False, float_buffer=False)
    im.colorspace_settings.name = 'sRGB' if farbe else 'Non-Color'; return im
print('Materialien fertig'); bpy.ops.wm.save_as_mainfile(filepath=D + '/roller_b.blend')

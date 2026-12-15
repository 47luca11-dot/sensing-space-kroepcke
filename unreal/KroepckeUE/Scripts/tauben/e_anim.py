# Taube: Clips (60 fps) per Prozedur + Bein-/Hals-IK keyen -> taube_anim.blend + tempo.json
# blender -b taube_bau.blend --python e_anim.py
import bpy, os, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion

D = os.path.dirname(bpy.data.filepath)
sc = bpy.context.scene; sc.render.fps = 60; sc.render.fps_base = 1
arm = bpy.data.objects["Armature"]; B = arm.data.bones; PB = arm.pose.bones
bpy.context.view_layer.objects.active = arm
REST = {b.name: b.matrix_local.copy() for b in B}
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
L1 = (REST["schenkel.L"].translation - B["schenkel.L"].tail_local).length
LEN = {b.name: b.length for b in B}


def ql(bone, achse, grad):
    a = REST[bone].to_3x3().inverted() @ Vector(achse)
    return Quaternion(a.normalized(), math.radians(grad))


def spiegel(rots): return [((a[0], -a[1], -a[2]), g) for a, g in rots]


def sm(x, a, b):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def welle(t, f, ph=0.0): return math.sin(2 * math.pi * (f * t + ph))


def lerp(a, b, t): return a + (b - a) * t


def ip(keys, t):
    """stückweise glatt interpolieren: keys = [(t, wert), ...]"""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = sm(t, t0, t1)
            if isinstance(v0, (tuple, list)): return tuple(lerp(a, b, u) for a, b in zip(v0, v1))
            return lerp(v0, v1, u)
    return keys[-1][1]


def matrix_aus(ursprung, yachse, xhint=X):
    y = yachse.normalized(); x = (xhint - y * xhint.dot(y)).normalized(); z = x.cross(y)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = ursprung; return m


def zwei_glied(a, ziel, l1, l2, biege):
    d = ziel - a; D_ = min(max(d.length, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-5)
    dn = d.normalized(); ca = (l1 * l1 + D_ * D_ - l2 * l2) / (2 * l1 * D_); sa = math.sqrt(max(0, 1 - ca * ca))
    p = biege.cross(dn).normalized()
    m = a + (dn * ca + p * sa) * l1
    e = m + (ziel - m).normalized() * l2
    return m, e


FUSS0 = {s: REST["zehe." + s].translation.copy() for s in "LR"}
KOPF0 = REST["kopf"].translation.copy()


def pose(p):
    """p: dict mit rot{bone:[(achse,grad)]}, loc_koerper, skal{bone:s}, fuss{L/R:(Vector, kruemm)}, kopf (ziel, rotationsliste)"""
    for pb in PB:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    for b, rots in p.get("rot", {}).items():
        q = Quaternion()
        for a, g in rots: q = ql(b, a, g) @ q
        PB[b].rotation_quaternion = q
    if "loc_koerper" in p:
        PB["koerper"].location = REST["koerper"].to_3x3().inverted() @ Vector(p["loc_koerper"])
    for b, s in p.get("skal", {}).items(): PB[b].scale = (s, s, s)
    bpy.context.view_layer.update()
    # Hals + Kopf
    if "kopf" in p:
        ziel, rots = p["kopf"]
        ziel = Vector(ziel)
        a = PB["hals1"].head.copy()
        m, e = zwei_glied(a, ziel, LEN["hals1"], LEN["hals2"], X)
        PB["hals1"].matrix = matrix_aus(a, m - a); bpy.context.view_layer.update()
        PB["hals2"].matrix = matrix_aus(m, e - m); bpy.context.view_layer.update()
        R = REST["kopf"].to_3x3()
        for ax, g in rots: R = Matrix.Rotation(math.radians(g), 3, Vector(ax)) @ R
        mk = R.to_4x4(); mk.translation = ziel
        PB["kopf"].matrix = mk; bpy.context.view_layer.update()
    # Beine
    for s, (fz, kr) in p.get("fuss", {}).items():
        k = PB["schenkel." + s].head.copy(); fz = Vector(fz)
        j, f = zwei_glied(k, fz, LEN["schenkel." + s], LEN["lauf." + s], -X)
        PB["schenkel." + s].matrix = matrix_aus(k, j - k); bpy.context.view_layer.update()
        PB["lauf." + s].matrix = matrix_aus(j, f - j); bpy.context.view_layer.update()
        mz = Matrix.Rotation(math.radians(kr), 3, X) @ REST["zehe." + s].to_3x3()
        mz = mz.to_4x4(); mz.translation = f; PB["zehe." + s].matrix = mz; bpy.context.view_layer.update()


def keyen(f):
    for pb in PB:
        pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f); pb.keyframe_insert("scale", frame=f)


def clip(name, n, fn):
    act = bpy.data.actions.new(name); act.use_fake_user = True
    if arm.animation_data is None: arm.animation_data_create()
    arm.animation_data.action = act
    for f in range(n + 1):
        t = f / 60.0; pose(fn(t, f / n)); keyen(f)
    try: act.frame_range = (0, n); act.use_frame_range = True
    except Exception: pass
    print("Clip", name, n, "Frames")


# ---------- Bausteine ----------
ZU = {"fluegelzu.L": 1.0, "fluegelzu.R": 1.0, "oberarm.L": 0.01, "oberarm.R": 0.01}
AUF = {"fluegelzu.L": 0.01, "fluegelzu.R": 0.01, "oberarm.L": 1.0, "oberarm.R": 1.0}


def fluegel(flap, sweep=0.0, twist=0.0, ell=0.0, hand=0.0, hand_dip=0.0, facher=0.0, hs_twist=0.0, falten=0.0):
    """Rotationen für den linken Flügel (Grad). flap>0 hoch, sweep>0 nach vorn, twist>0 Vorderkante runter,
    ell = Ellbogen beugen, hand = Handgelenk beugen (Spitze nach hinten), facher>0 Handschwingen spreizen, falten 0..1 stapeln"""
    r = {"oberarm.L": [(Y, -flap), (Z, -sweep), (X, twist)],
         "unterarm.L": [(Z, -ell * 1.25)],
         "hand.L": [(Z, hand + ell * 0.35), (Y, hand_dip), (X, hs_twist * 0.5)]}
    for i in range(10):
        w = (i - 4.5) / 4.5          # -1 innen (P1) .. +1 außen (P10)
        r["hs%d.L" % (i + 1)] = [(Z, -facher * w * 4 + falten * (8 + 5.5 * (9 - i))), (X, hs_twist * (0.3 + 0.7 * (i / 9)))]
    return r


def beide(r):
    out = dict(r)
    for b, rots in r.items():
        if b.endswith(".L"): out[b[:-2] + ".R"] = spiegel(rots)
    return out


def schwanz(hoch=0.0, facher=0.0):
    return {"schwanz": [(X, hoch)], "schwanz_f.L": [(Z, -facher)], "schwanz_f.R": [(Z, facher)]}


def koerper(pitch=0.0, roll=0.0, yaw=0.0):
    return {"koerper": [(X, pitch), (Y, roll), (Z, yaw)]}


def kopf_welt(dy=0.0, dz=0.0, nick=0.0, dreh=0.0, kipp=0.0, pitch_k=0.0, lz=0.0):
    """Kopfziel relativ zur Ruhelage mitgedreht mit Körper-Nicken pitch_k (Grad) um den Körper-Drehpunkt"""
    c = REST["koerper"].translation
    p = KOPF0 - c
    R = Matrix.Rotation(math.radians(pitch_k), 3, X)
    ziel = c + R @ p + Vector((0, -dy, dz + lz))
    rots = [(X, nick + pitch_k * 0.3), (Z, dreh)]
    if kipp:
        fw = (Matrix.Rotation(math.radians(dreh), 3, Z) @ Vector((0, -1, 0)))
        rots.append((tuple(fw), kipp))
    return (tuple(ziel), rots)


def stand(s, dy=0.0, dz=0.0, kr=0.0):
    f = FUSS0[s].copy(); return (f + Vector((0, dy, dz)), kr)


FLUG_BEINE = {s: ((0.016 if s == "L" else -0.016, 0.040, 0.072), 55) for s in "LR"}
tempo = {"fps": 60, "clips": {}}

# ---------- Stehen (3 s) ----------
def f_stehen(t, u):
    atm = welle(t, 0.9)
    blick = ip([(0, 0), (0.8, 0), (0.9, 14), (1.6, 14), (1.7, -6), (2.4, -6), (2.5, 0), (3.0, 0)], t)
    r = {}
    r.update(koerper(pitch=0.6 * atm)); r.update(schwanz(hoch=1.5 * atm + 3 * sm(t, 1.9, 2.0) * (1 - sm(t, 2.05, 2.25))))
    return dict(rot=r, skal=ZU, loc_koerper=(0, 0, 0.0006 * atm), kopf=kopf_welt(dz=0.0015 * atm, dreh=blick, kipp=blick * 0.4, pitch_k=0.6 * atm),
                fuss={"L": stand("L"), "R": stand("R")})


clip("Taube_Stehen", 180, f_stehen)

# ---------- Gehen (0,6 s Zyklus, 2 Schritte) ----------
V_GEH = 0.18; N_G = 36; STANCE = 24 / 36.0
REICH = V_GEH * (N_G / 60.0) * STANCE / 2


def fuss_geh(s, u):
    ph = (u + (0.5 if s == "R" else 0.0)) % 1.0
    sw = 1 - STANCE
    if ph < sw:                     # Schwung: nach vorn, angehoben
        q = ph / sw; dy = lerp(REICH, -REICH, sm(q, 0, 1)); dz = 0.014 * math.sin(math.pi * q); kr = 35 * math.sin(math.pi * q)
    else:
        q = (ph - sw) / STANCE; dy = lerp(-REICH, REICH, q); dz = 0.0; kr = 0.0
    return stand(s, dy - 0.004, dz, kr)


def kopf_geh(u):
    # je Schritt: Halten (Kopf weltfest, rückwärts relativ) 2/3, Stoß nach vorn 1/3
    ph = (u * 2) % 1.0; A = V_GEH * 0.3 * (2 / 3) / 2
    if ph < 1 / 3: d = lerp(-A, A, sm(ph * 3, 0, 1))
    else: d = lerp(A, -A, (ph - 1 / 3) * 1.5)
    return d + 0.006


def f_gehen(t, u):
    r = koerper(pitch=2.0 + 1.0 * welle(u, 2), roll=3.0 * welle(u, 1, 0.25), yaw=2.5 * welle(u, 1, 0.25))
    r.update(schwanz(hoch=-1.5 * welle(u, 2)))
    return dict(rot=r, skal=ZU, loc_koerper=(0.002 * welle(u, 1, 0.25), 0, -0.0055 + 0.0015 * welle(u, 2, 0.25)),
                kopf=kopf_welt(dy=kopf_geh(u), dz=-0.004 + 0.002 * welle(u, 2), pitch_k=2.0),
                fuss={"L": fuss_geh("L", u), "R": fuss_geh("R", u)})


clip("Taube_Gehen", N_G, f_gehen)
tempo["clips"]["Taube_Gehen"] = {"tempo": V_GEH}

# ---------- Picken (1,3 s) ----------
def f_picken(t, u):
    runter = ip([(0, 0), (0.22, 1), (0.85, 1), (1.12, 0), (1.3, 0)], t)
    pk = 0.0
    for t0 in (0.28, 0.45, 0.62, 0.79): pk += math.exp(-((t - t0) / 0.035) ** 2)
    pitch_k = 28 * runter
    c = REST["koerper"].translation
    ziel = Vector((0, -0.088 - 0.012 * runter, lerp(KOPF0.z, 0.046 + 0.010 * (1 - pk), runter)))
    ziel = Vector((0, lerp(KOPF0.y, -0.098, runter), lerp(KOPF0.z, 0.050 + 0.011 * (1 - pk), runter)))
    rots = [(X, 72 * runter - 8 * pk * runter), (Z, 6 * welle(t, 1.3) * runter)]
    r = koerper(pitch=pitch_k); r.update(schwanz(hoch=10 * runter))
    return dict(rot=r, skal=ZU, loc_koerper=(0, 0.004 * runter, -0.010 * runter), kopf=(tuple(ziel), rots),
                fuss={"L": stand("L"), "R": stand("R")})


clip("Taube_Picken", 78, f_picken)

# ---------- Umschauen (2,5 s) ----------
def f_umschauen(t, u):
    dreh = ip([(0, 0), (0.12, 38), (0.7, 38), (0.8, 30), (1.15, 30), (1.27, -42), (1.9, -42), (2.0, -10), (2.3, -10), (2.5, 0)], t)
    kipp = ip([(0, 0), (0.12, 18), (0.7, 18), (0.8, 6), (1.15, 6), (1.27, -20), (1.9, -20), (2.0, 0), (2.5, 0)], t)
    hoch = ip([(0, 0), (0.15, 1), (2.2, 1), (2.5, 0)], t)
    r = koerper(pitch=-3 * hoch, yaw=dreh * 0.12); r.update(schwanz(hoch=2 * hoch))
    return dict(rot=r, skal=ZU, loc_koerper=(0, 0, 0.003 * hoch),
                kopf=kopf_welt(dy=-0.004 * hoch, dz=0.008 * hoch, dreh=dreh, kipp=kipp, nick=-4 * hoch, pitch_k=-3 * hoch),
                fuss={"L": stand("L"), "R": stand("R")})


clip("Taube_Umschauen", 150, f_umschauen)

# ---------- Fliegen (Schlag 6 Hz, 2 Schläge) ----------
def flug_fluegel(ph, kraft=1.0, langsam=0.0):
    flap = 8 + (47 + 15 * langsam) * kraft * math.cos(2 * math.pi * ph)
    hoch = max(0.0, math.sin(2 * math.pi * (ph - 0.5)))           # Aufschlag-Phase
    ell = 34 * hoch * (1 + 0.4 * langsam); hand = 38 * hoch * (1 + 0.5 * langsam)
    twist = 12 * math.sin(2 * math.pi * ph) * kraft - 4
    sweep = 10 * math.sin(2 * math.pi * ph) * kraft + 6 * langsam
    return fluegel(flap, sweep=sweep, twist=twist, ell=ell, hand=hand, hand_dip=-10 * hoch, facher=3 * hoch + 4 * langsam,
                   hs_twist=-45 * hoch * (0.4 + langsam), falten=0.08 * hoch)


def f_fliegen(t, u):
    ph = (u * 2) % 1.0
    r = beide(flug_fluegel(ph)); r.update(koerper(pitch=-4 + 2 * math.sin(2 * math.pi * ph))); r.update(schwanz(hoch=-2, facher=2))
    return dict(rot=r, skal=AUF, loc_koerper=(0, 0, -0.004 * math.cos(2 * math.pi * ph)), kopf=kopf_welt(dy=-0.006, dz=-0.004, nick=6, pitch_k=-4),
                fuss=FLUG_BEINE)


clip("Taube_Fliegen", 20, f_fliegen)

# ---------- Gleiten (2 s, Flügel in V) ----------
def f_gleiten(t, u):
    s = welle(u, 1); s2 = welle(u, 2, 0.3)
    r = beide(fluegel(24 + 3 * s, sweep=4 + 2 * s2, twist=-2 + 1.5 * s2, ell=8, hand=6, facher=2))
    r.update(koerper(pitch=6 + 1.5 * s)); r.update(schwanz(hoch=-4, facher=10 + 4 * s2))
    return dict(rot=r, skal=AUF, kopf=kopf_welt(dy=-0.006, dz=-0.004, nick=8, pitch_k=6), fuss=FLUG_BEINE)


clip("Taube_Gleiten", 120, f_gleiten)

# ---------- Start (0,6 s): Ducken, Absprung, Flügel auf, Klatschen über dem Rücken ----------
def f_start(t, u):
    duck = ip([(0, 0), (0.10, 1), (0.16, 1), (0.22, -0.4), (0.3, 0)], t)
    offen = t > 0.10
    if not offen:
        r = {}
        skal = ZU
    else:
        tt = t - 0.10
        ph = (tt * 9.0 + 0.92) % 1.0                                   # ~9 Hz, beginnt oben
        k = min(1.0, tt / 0.06)
        fl = flug_fluegel(ph, kraft=1.25, langsam=1.0)
        # erste Öffnung: von angelegt (nach hinten, gefaltet) aufklappen
        if tt < 0.06:
            fl = fluegel(lerp(30, 70, k), sweep=lerp(-55, 0, k), ell=lerp(70, 20, k), hand=lerp(80, 30, k), falten=lerp(1, 0.1, k))
        r = beide(fl); skal = AUF
    pitch = -12 * duck - 24 * sm(t, 0.12, 0.3)
    r.update(koerper(pitch=pitch)); r.update(schwanz(hoch=-8 * sm(t, 0.1, 0.3), facher=25 * sm(t, 0.12, 0.3)))
    hoch_b = 0.012 * sm(t, 0.14, 0.24)
    if t < 0.2:
        fuss = {s: stand(s, 0.0, 0.0, 0.0) for s in "LR"}
    else:
        k2 = sm(t, 0.2, 0.42)
        fuss = {s: (tuple(Vector(stand(s)[0]).lerp(Vector(FLUG_BEINE[s][0]), k2)), 55 * k2) for s in "LR"}
    return dict(rot=r, skal=skal, loc_koerper=(0, 0.004 * duck, -0.014 * max(duck, 0) + hoch_b), fuss=fuss,
                kopf=kopf_welt(dy=0.008 * duck - 0.006 * sm(t, 0.2, 0.4), dz=-0.008 * max(duck, 0), nick=-4, pitch_k=pitch))


clip("Taube_Start", 36, f_start)

# ---------- Landen (1,2 s) ----------
def f_landen(t, u):
    an = sm(t, 0.0, 0.5)                                    # Aufrichten
    auf = t >= 0.92
    if t < 0.62:
        ph = (t * 6.5 + 0.0) % 1.0
        fl = flug_fluegel(ph, kraft=1.2, langsam=1.0)
        fl["oberarm.L"].append((Z, -18 * an))                 # nach vorn bremsen
    elif t < 0.80:
        k = sm(t, 0.62, 0.72)
        fl = fluegel(lerp(30, 62, k), sweep=lerp(18, 6, k), ell=10, hand=8, facher=6)
    else:
        k = sm(t, 0.80, 0.92)
        fl = fluegel(lerp(62, 30, k), sweep=lerp(6, -55, k), ell=lerp(10, 70, k), hand=lerp(8, 80, k), falten=k)
    r = beide(fl) if not auf else {}
    skal = ZU if auf else AUF
    pitch = -48 * an * (1 - sm(t, 0.62, 0.85)) - 6 * sm(t, 0.62, 0.85) * (1 - sm(t, 0.9, 1.15))
    r.update(koerper(pitch=pitch)); r.update(schwanz(hoch=-14 * an * (1 - sm(t, 0.7, 1.0)), facher=34 * an * (1 - sm(t, 0.75, 1.05))))
    if t < 0.62:
        vor = sm(t, 0.15, 0.55)
        fuss = {s: (tuple(Vector(FLUG_BEINE[s][0]).lerp(Vector(stand(s, -0.022, 0.006)[0]), vor)), lerp(55, 0, vor)) for s in "LR"}
        kn = 0.0
    else:
        fuss = {s: stand(s) for s in "LR"}
        kn = math.exp(-((t - 0.68) / 0.07) ** 2)
    return dict(rot=r, skal=skal, loc_koerper=(0, 0, -0.012 * kn), fuss=fuss,
                kopf=kopf_welt(dy=-0.006 * (1 - sm(t, 0.7, 1.0)) + 0.012 * kn, dz=-0.004 * kn, nick=6 - 10 * an, pitch_k=pitch))


clip("Taube_Landen", 72, f_landen)


# ---------- Kurvenflug (links; rechts gespiegelt): innerer Flügel kürzer schlagend + gebeugt, äußerer voll ----------
def asym(r_innen, r_aussen, innen="L"):
    out = {}
    for b, rots in r_innen.items(): out[b if innen == "L" else b[:-2] + ".R"] = rots if innen == "L" else spiegel(rots)
    for b, rots in r_aussen.items(): out[b[:-2] + ".R" if innen == "L" else b] = spiegel(rots) if innen == "L" else rots
    return out


def f_kurve(seite):
    def f(t, u):
        ph = (u * 2) % 1.0
        ri = flug_fluegel(ph, kraft=0.78); ri["oberarm.L"].append((Z, -6)); ri["unterarm.L"].append((Z, -10))
        ra = flug_fluegel((ph + 0.03) % 1.0, kraft=1.15)
        r = asym(ri, ra, seite)
        sg = 1 if seite == "L" else -1
        r.update(koerper(pitch=-3, roll=-8 * sg, yaw=4 * sg))
        r.update({"schwanz": [(X, -3), (Y, -14 * sg)], "schwanz_f.L": [(Z, -8 - 6 * sg)], "schwanz_f.R": [(Z, 8 - 6 * sg)]})
        return dict(rot=r, skal=AUF, loc_koerper=(0, 0, -0.004 * math.cos(2 * math.pi * ph)),
                    kopf=kopf_welt(dy=-0.006, dz=-0.004, nick=6, dreh=14 * sg, kipp=10 * sg, pitch_k=-3), fuss=FLUG_BEINE)
    return f


clip("Taube_Kurve_L", 20, f_kurve("L"))
clip("Taube_Kurve_R", 20, f_kurve("R"))


# ---------- Sinkflug mit Flügelschlag: flache Schläge um hohe V-Stellung, Nase runter, Schwanz gespreizt ----------
def f_sinken(t, u):
    ph = (u * 2) % 1.0
    flap = 22 + 24 * math.cos(2 * math.pi * ph)
    hoch = max(0.0, math.sin(2 * math.pi * (ph - 0.5)))
    r = beide(fluegel(flap, sweep=4 + 5 * math.sin(2 * math.pi * ph), twist=-6 + 6 * math.sin(2 * math.pi * ph), ell=10 + 18 * hoch,
                      hand=8 + 24 * hoch, facher=3, hs_twist=-20 * hoch))
    r.update(koerper(pitch=9)); r.update(schwanz(hoch=-6, facher=16))
    return dict(rot=r, skal=AUF, loc_koerper=(0, 0, -0.003 * math.cos(2 * math.pi * ph)), kopf=kopf_welt(dy=-0.006, dz=-0.004, nick=12, pitch_k=9),
                fuss=FLUG_BEINE)


clip("Taube_Sinken", 20, f_sinken)


# ---------- Landeanflug (Schleife): Bremsschläge, Körper aufgerichtet, Schwanz weit gespreizt und gesenkt, Füße nach vorn ----------
def f_anflug(t, u):
    ph = u % 1.0
    fl = flug_fluegel(ph, kraft=0.9, langsam=1.0); fl["oberarm.L"].append((Z, -14))
    r = beide(fl); r.update(koerper(pitch=-34 + 3 * math.sin(2 * math.pi * ph))); r.update(schwanz(hoch=-16, facher=36))
    fuss = {s: (tuple(Vector(stand(s, -0.02, 0.012)[0])), 8) for s in "LR"}
    return dict(rot=r, skal=AUF, loc_koerper=(0, 0, -0.003 * math.cos(2 * math.pi * ph)), fuss=fuss,
                kopf=kopf_welt(dy=-0.012, dz=-0.004, nick=-4, pitch_k=-34))


clip("Taube_Anflug", 12, f_anflug)

for a in bpy.data.actions: tempo["clips"].setdefault(a.name, {}); tempo["clips"][a.name]["dauer"] = (a.frame_range[1] - a.frame_range[0]) / 60.0
json.dump(tempo, open(os.path.join(D, "tempo.json"), "w"), indent=1)
arm.animation_data.action = bpy.data.actions["Taube_Stehen"]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, "taube_anim.blend"))
print("FERTIG ANIM")

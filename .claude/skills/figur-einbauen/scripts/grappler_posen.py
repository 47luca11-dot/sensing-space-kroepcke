# Grappler-Clips (Seil-Gerät in der rechten Hand) – wird von gang.py / gang_bv12.py per exec im selben Namensraum geladen
# (nach sprung_posen.py) und nutzt deren Hilfen: rig, MW, MWi, REST, W, rot_um_gelenk, _EV, _ik2, handflaeche, finger_locker,
# ellbogen_dist, L_up, L_fo, L_th, L_sh, LEG, k, foot_rest_rot, ALLE_C, FINGER_K, smooth, lerp.
# Spezifikation: pipeline/grappler/BEWEGUNG.md. Blick der Figur -Y, links +X, oben +Z.
#
#   <id>_GrappleAim      Gerät rechts vorgestreckt (Daumen oben, Faust), Oberkörper eingedreht (rechte Schulter vor), linker Arm locker
#                        angewinkelt. Im Spiel nur Oberkörper-Spuren (additiv über Stehen/Gehen), Feinzielen prozedural. 2-s-Schleife.
#   <id>_GrappleFire     Rückstoß (0,3 s): Arm schlägt ~10° hoch, Ellbogen gibt nach, Schulter/Rumpf federn zurück.
#   <id>_GrappleHang     Pendel am Seil, Zeit = (swing+1)/2: -1 hinten oben (Beine angezogen) -> -0,5 Absturz (Beine schleppen nach)
#                        -> 0 Unterpunkt (Beine vor, Körper gestreckt) -> +0,5 Aufschwung (Hüfte beugt) -> +1 vorn oben (gehockt).
#                        Rechte Hand: Arm voll über Kopf in Seilrichtung, Schlüsselbein hochgezogen, Kopf links am Oberarm vorbei,
#                        Faust um den Griff. Ganzer Körper so um die Faust gedreht, dass der Schwerpunkt genau unter ihr hängt;
#                        Faust immer bei (0, 0, GH) -> im Spiel: Wurzel kippen (Drehpunkt Faust), Hochachse = bodyUp.
#   <id>_GrappleReel     Einholen (Zeit = reel 0..1): Zugpose (linkes Knie hoch, rechtes Bein nach hinten, linker Arm zurück)
#                        -> am Ende Beine voraus zur Wand/Kante, linke Hand greift nach vorn. Gleicher Seilrahmen wie Hang.
#   <id>_GrappleRelease  Lösen -> Stern-/Gleitpose (0..0,3 einmal, 0,3..1 ruhiges Gleiten als Pendel-Schleife).
#   <id>_GrappleFlip     Salto vorwärts aus dem Lösen bei hohem Tempo (gehockt, Drehung um den Schwerpunkt, öffnet in die Sternpose).
#   <id>_GrappleLedge    Hochziehen über die Dachkante (Zeit = ledge.k): Kante bei KANTE (Figurrahmen), beide Hände auf der Kante,
#                        Füße an der Wand, Klimmzug, Stütz, rechtes Knie aufs Dach, Aufstehen auf dem Dach.
#   <id>_GrappleLand     harte Landung: Abfangen in die tiefe Hocke, linke Hand stützt vorn, Gerät-Hand bleibt oben, Aufrichten.
#   <id>_GrappleRoll     Abrollen über die rechte Schulter bei sehr hohem Vertikaltempo, endet in der Laufhocke.
# Qualität: keine Knochen-Skalierung (nur Drehungen + Becken-Verschiebung), Ellbogen/Knie nur beugen (analytische IK _ik2),
# Biegung über 4 Wirbel + Hals verteilt, Schlüsselbein bewegt mit, Handgelenk max. 45°, Unterarm-Drall max. 60°.
# Übergänge: Catmull-Rom-Spline zwischen den Schlüsselposen (keine Stop-and-go-Glättung je Abschnitt), Beine/Arme laufen dem
# Rumpf leicht nach (Überlappung).
import math
from mathutils import Vector, Matrix, Quaternion

GH = 2.05                        # Faust (Griffpunkt) über der Wurzel in Hang/Reel – Mechanik: grip = pos + bodyUp * 2,05
KANTE = Vector((0.0, -0.20, 1.98))   # Dachkante im Ledge-Clip (Figurrahmen): 20 cm vor der Wurzel, 1,98 m hoch
OBERKOERPER = ["spine.003", "spine.004", "spine.005", "spine.006", "shoulder.L", "shoulder.R"]   # für carlos.js (Aim/Fire additiv)

def _upd(): bpy.context.view_layer.update()

def _aus():
    for c in ALLE_C: c.mute = True

# ---------------------------------------------------------------- Spline über Schlüsselposen (stetige Geschwindigkeit)
def _spline(p, keys, schleife=False):
    """keys = [(p, dict)], Werte Zahl oder Tupel. Catmull-Rom (nicht-uniform), Enden mit Tangente 0 bzw. zyklisch."""
    ps = [q for q, _ in keys]; n = len(keys)
    if schleife: p = p % 1.0
    if p <= ps[0] and not schleife: return dict(keys[0][1])
    if p >= ps[-1] and not schleife: return dict(keys[-1][1])
    i = max(0, min(n - 2, max(j for j in range(n) if ps[j] <= p)))
    p0, p1 = ps[i], ps[i + 1]; t = (p - p0) / max(1e-6, p1 - p0)
    def nb(j):
        if schleife: return keys[j % n][1], ps[j % n] + (j // n) * 1.0
        j = max(0, min(n - 1, j)); return keys[j][1], ps[j]
    (a, pa), (b, pb_) = nb(i - 1), nb(i + 2)
    A, B = keys[i][1], keys[i + 1][1]
    h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t; h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
    dp = p1 - p0
    def tang(vl, vj, vr, ql, qj, qr, ende):
        # monotone Tangente (Fritsch-Carlson-artig): an Extremen/Plateaus 0 -> kein Überschwingen über die Schlüsselwerte
        if ende: return 0.0
        s1 = (vj - vl) / max(1e-6, qj - ql); s2 = (vr - vj) / max(1e-6, qr - qj)
        if s1 * s2 <= 0: return 0.0
        m = (vr - vl) / max(1e-6, qr - ql)
        m = max(-3 * min(abs(s1), abs(s2)), min(3 * min(abs(s1), abs(s2)), m))
        return m * dp
    out = {}
    e0 = (not schleife) and i == 0; e1 = (not schleife) and i + 1 == n - 1
    for kk in A:
        va, vb = A[kk], B.get(kk, A[kk]); vm = a.get(kk, va); vp = b.get(kk, vb)
        def eins(x0, x1, xm, xp):
            m0 = tang(xm, x0, x1, pa, p0, p1, e0); m1 = tang(x0, x1, xp, p0, p1, pb_, e1)
            return h00 * x0 + h10 * m0 + h01 * x1 + h11 * m1
        out[kk] = tuple(eins(*z) for z in zip(va, vb, vm, vp)) if isinstance(va, tuple) else eins(va, vb, vm, vp)
    return out

# ---------------------------------------------------------------- Bausteine
def rumpf(lean=0.0, roll=0.0, yaw=0.0, off=(0, 0, 0), kn=0.0, kr=0.0, ky=0.0):
    """lean + = nach vorn beugen, roll + = Oberkörper nach links neigen, yaw + = nach links drehen (rechte Schulter vor).
    Becken trägt 30 %, Lende/Brust 30/25/15 %; Hals/Kopf (kn nicken + = Kinn runter, kr, ky) über 3 Wirbel verteilt."""
    rot_um_gelenk("spine", _EV(pitch=lean * 0.30, roll=roll * 0.25, yaw=yaw * 0.25), Vector(off) * k)
    rot_um_gelenk("spine.001", _EV(pitch=lean * 0.30, roll=roll * 0.30, yaw=yaw * 0.30))
    rot_um_gelenk("spine.002", _EV(pitch=lean * 0.25, roll=roll * 0.28, yaw=yaw * 0.28))
    rot_um_gelenk("spine.003", _EV(pitch=lean * 0.15, roll=roll * 0.17, yaw=yaw * 0.17))
    for n, a in (("spine.004", 0.30), ("spine.005", 0.30), ("spine.006", 0.40)):
        rot_um_gelenk(n, _EV(pitch=kn * a, roll=kr * a, yaw=ky * a))

def schluessel(s, heben=0.0, vor=0.0):
    """Schlüsselbein: heben (Grad, Schulter hoch), vor (Grad, Protraktion)."""
    sg = 1 if s == "L" else -1
    rot_um_gelenk("shoulder." + s, Matrix.Rotation(math.radians(-sg * heben), 3, 'Y') @ Matrix.Rotation(math.radians(-sg * vor), 3, 'Z'))

def arm(s, d, beuge, pol):
    """Handgelenk in Richtung d (Welt, ab Schultergelenk), Ellbogen beuge Grad, Pol-Versatz pol (Welt, *k) ab Schulter."""
    S = W("upper_arm." + s); d = Vector(d).normalized()
    _ik2("arm" + s, S + d * ellbogen_dist(L_up[s], L_fo[s], beuge), S + Vector(pol) * k)

def arm_auf(s, ziel, pol):
    S = W("upper_arm." + s); _ik2("arm" + s, Vector(ziel), S + Vector(pol) * k)

def bein_w(s, flex, knie, abd=0.0, rot=0.0, plantar=20.0):
    """Bein aus Winkeln (Grad, im aufrechten Rahmen): flex Hüftbeugung nach vorn (- = nach hinten), knie Beugung,
    abd seitlich weg (- = kreuzen), rot Kniedrehung nach außen, plantar Fußspitze nach unten."""
    sg = 1 if s == "L" else -1
    hp = W("thigh." + s)
    Ra = Matrix.Rotation(math.radians(-sg * abd), 3, 'Y')
    d_th = Ra @ Matrix.Rotation(math.radians(-flex), 3, 'X') @ Vector((0, 0, -1))
    achse = Ra @ Vector((1, 0, 0))
    d_sh = Matrix.Rotation(math.radians(knie), 3, achse) @ d_th
    K = hp + d_th * L_th; A = K + d_sh * L_sh
    kv = (d_th - d_sh); kv = kv.normalized() if kv.length > 1e-3 else Vector((0, -1, 0))
    kv = Matrix.Rotation(math.radians(-sg * rot), 3, (A - hp).normalized()) @ kv
    _ik2("leg" + s, A, K + kv * 0.5)
    fuss(s, plantar)

def bein_auf(s, ziel, pol_dir=(0, -1, 0), plantar=0.0, flach=0.0):
    hp = W("thigh." + s); ziel = Vector(ziel); d = ziel - hp
    if d.length > 0.998 * (L_th + L_sh): ziel = hp + d.normalized() * 0.998 * (L_th + L_sh)
    _ik2("leg" + s, ziel, (hp + ziel) * 0.5 + Vector(pol_dir) * 0.6)
    fuss(s, plantar, flach)

def fuss(s, plantar=0.0, flach=0.0):
    """Fuß folgt dem Unterschenkel (Knöchel wie in der Ruhepose) + Plantarflexion; flach = 1 -> flach auf dem Boden (Welt)."""
    _upd()
    pb = rig.pose.bones["foot." + s]
    ax = (MW @ rig.pose.bones["shin." + s].matrix).to_3x3().normalized().col[0]
    ax = ax if ax.x >= 0 else -ax                                  # Scharnier immer nach +X (links): + = Spitze runter
    Mf = (MW @ pb.matrix).to_3x3().normalized()
    Rf = Matrix.Rotation(math.radians(plantar), 3, ax) @ Mf
    flach = max(0.0, min(1.0, flach))
    if flach > 0:
        Rflat = Matrix.Rotation(math.radians(-plantar * 0.0), 3, 'X') @ foot_rest_rot[s]
        Rf = Rf.to_quaternion().slerp(Rflat.to_quaternion(), flach).to_matrix()
    M = Rf.to_4x4(); M.translation = (MW @ pb.matrix).translation
    pb.matrix = MWi @ M; _upd()

def _ww(n, end="head"):
    pb = rig.pose.bones[n]; return MW @ (pb.head if end == "head" else pb.tail)

def hand_zu(s, ziel, staerke=1.0, unterarm=0.6):
    """Handfläche zur Welt-Richtung ziel drehen: Unterarm-Drall (max 60°) + Handgelenk (max 45°)."""
    ziel = Vector(ziel).normalized()
    if "f_middle.01." + s not in rig.pose.bones: return
    for bone, anteil, grenze in (("forearm." + s, unterarm, 60), ("hand." + s, 1.0, 45)):
        n = handflaeche(s)
        if n is None: return
        a = (_ww(bone, "tail") - _ww(bone)).normalized() if bone.startswith("forearm") else (_ww("f_middle.01." + s) - _ww("hand." + s)).normalized()
        n_p = n - a * n.dot(a); t_p = ziel - a * ziel.dot(a)
        if n_p.length < 1e-4 or t_p.length < 1e-4: continue
        n_p.normalize(); t_p.normalize()
        ang = math.atan2(a.dot(n_p.cross(t_p)), max(-1.0, min(1.0, n_p.dot(t_p)))) * anteil * staerke
        ang = max(-math.radians(grenze), min(math.radians(grenze), ang))
        rot_um_gelenk(bone, Matrix.Rotation(ang, 3, a))

def handgelenk(s, streck=0.0, ulnar=0.0):
    """Handgelenk strecken (+ = Handrücken hoch) / zur Kleinfingerseite kippen, Achsen aus der Handfläche."""
    n = handflaeche(s)
    if n is None: return
    a = (_ww("f_middle.01." + s) - _ww("hand." + s)).normalized(); q = a.cross(n).normalized()
    if streck: rot_um_gelenk("hand." + s, Matrix.Rotation(math.radians(-streck), 3, q))
    if ulnar: rot_um_gelenk("hand." + s, Matrix.Rotation(math.radians(ulnar), 3, n))

FAUST = {"f_index": (48, 70, 30), "f_middle": (54, 74, 36), "f_ring": (58, 74, 36), "f_pinky": (60, 66, 18)}   # Endglieder gesamt <= ~90°
def faust(s, staerke=1.0):
    """Finger um den Griff schließen (Grundglied/Mittel/End), Daumen legt sich über Zeige-/Mittelfinger.
    Gescannte, verschmolzene Finger (haende_wie_gescannt) etwas schwächer, damit die Splat-Finger nicht knicken."""
    f_ = staerke * (0.8 if s in rig.get("haende_wie_gescannt", "") else 1.0)
    for f, kr in FAUST.items():
        for i, c in enumerate(kr, 1):
            pb = rig.pose.bones.get(f"{f}.0{i}.{s}")
            if pb is not None: pb.rotation_quaternion = Quaternion((1, 0, 0), -math.radians(c * f_))
    _upd()
    n = handflaeche(s)
    if n is None: return
    for i, c in ((1, 22), (2, 28), (3, 26)):
        nm = f"thumb.0{i}.{s}"
        if nm not in rig.pose.bones: continue
        d = (_ww(nm, "tail") - _ww(nm)).normalized(); ax = d.cross(n)
        if ax.length < 1e-4: continue
        rot_um_gelenk(nm, Matrix.Rotation(math.radians(c * f_), 3, ax.normalized()))

def faust_pos(s="R"):
    """Griffpunkt in der Faust (Seilaustritt des Geräts): 85 % vom Handgelenk zum Mittelfinger-Grundgelenk."""
    h = _ww("hand." + s)
    m = _ww("f_middle.01." + s) if "f_middle.01." + s in rig.pose.bones else _ww("hand." + s, "tail")
    return h + (m - h) * 0.85

MASSE = [("spine", 0.11), ("spine.001", 0.10), ("spine.002", 0.10), ("spine.003", 0.16), ("spine.004", 0.02), ("spine.005", 0.02),
         ("spine.006", 0.07), ("upper_arm.L", 0.028), ("upper_arm.R", 0.028), ("forearm.L", 0.016), ("forearm.R", 0.016),
         ("hand.L", 0.006), ("hand.R", 0.006), ("thigh.L", 0.10), ("thigh.R", 0.10), ("shin.L", 0.0465), ("shin.R", 0.0465),
         ("foot.L", 0.0145), ("foot.R", 0.0145)]
def schwerpunkt():
    s_ = Vector(); m = 0.0
    for n, w in MASSE: s_ += (_ww(n) + _ww(n, "tail")) * 0.5 * w; m += w
    return s_ / m

def koerper_drehen(R3, pivot, off=Vector()):
    """ganze Figur (Wurzelknochen) um einen Welt-Punkt drehen und verschieben – Kinder folgen, keine Längenänderung."""
    pb = rig.pose.bones["spine"]; M0 = MW @ pb.matrix
    Mw = Matrix.Translation(pivot + off) @ R3.to_4x4() @ Matrix.Translation(-pivot) @ M0
    pb.matrix = MWi @ Mw; _upd()

def am_seil(kipp=0.0, roll_extra=0.0):
    """Seilrahmen: Figur um die Faust drehen, bis der Schwerpunkt genau darunter hängt (Seil = Körperachse),
    optional kipp (Grad, + = Füße nach vorn) für Zug-Posen; danach Faust auf (0, 0, GH)."""
    _upd(); F = faust_pos("R"); C = schwerpunkt()
    R = (C - F).normalized().rotation_difference(Vector((0, 0, -1))).to_matrix()
    if kipp or roll_extra:
        R = Matrix.Rotation(math.radians(-kipp), 3, 'X') @ Matrix.Rotation(math.radians(roll_extra), 3, 'Y') @ R
    koerper_drehen(R, F)
    koerper_drehen(Matrix.Identity(3), Vector(), Vector((0, 0, GH)) - faust_pos("R"))

def seilarm(heben=24.0, d=(0.06, -0.10, 1.0), beuge=6.0, drall_vor=0.3):
    """rechter Arm voll über Kopf in Seilrichtung, Ellbogen außen/hinten, Faust um den Griff (Daumen zum Kopf)."""
    schluessel("R", heben=heben, vor=4)
    arm("R", d, beuge, (-0.40, 0.22, 0.05))
    hand_zu("R", (1.0, -drall_vor, 0.0)); handgelenk("R", streck=8, ulnar=6)
    faust("R")

def balance_arm(x, y, z, beuge, heben=6.0):
    """linker Arm frei: Richtung (x + = außen, y + = hinten, z + = hoch), Ellbogen locker, Handfläche nach unten-hinten."""
    schluessel("L", heben=heben, vor=0)
    arm("L", (x, y, z), beuge, (0.30, 0.30, -0.25))
    hand_zu("L", (0.1, 0.35, -1.0), staerke=0.7)

# ---------------------------------------------------------------- Zielen / Abschuss (nur Oberkörper wird im Spiel benutzt)
def _zielpose(atem=0.0, hoch=0.0, beuge_r=10.0, rueck=0.0):
    _aus()
    rumpf(lean=2 + atem - rueck * 3, roll=0, yaw=22 - rueck * 3, kn=-4, kr=0, ky=-20 + rueck * 2)
    schluessel("R", heben=6 + hoch * 0.4, vor=12 - rueck * 8)
    S = W("upper_arm.R")
    d = Vector((0.0, -1.0, 0.06 + math.tan(math.radians(hoch))))
    arm("R", d, beuge_r, (-0.20, 0.10, -0.45))
    hand_zu("R", (1.0, 0.0, 0.25)); handgelenk("R", streck=4 + hoch * 0.5, ulnar=-4)
    schluessel("L", heben=2, vor=6)
    arm("L", (0.18, -0.55, -0.82), 78, (0.25, 0.30, -0.30))
    hand_zu("L", (-1.0, 0.0, 0.3), staerke=0.8)
    finger_locker(FINGER_K); faust("R")

def pose_aim(p):
    _zielpose(atem=0.8 * math.sin(2 * math.pi * p))

FIRE_KEYS = [(0.0, dict(h=0.0, b=10.0, r=0.0)), (0.12, dict(h=11.0, b=24.0, r=1.0)), (0.35, dict(h=4.0, b=16.0, r=0.4)), (1.0, dict(h=0.0, b=10.0, r=0.0))]
def pose_fire(p):
    K = _spline(p, FIRE_KEYS); _zielpose(hoch=K["h"], beuge_r=K["b"], rueck=K["r"])

# ---------------------------------------------------------------- Pendel am Seil
# Werte: lean/roll/yaw Rumpf, kn/kr Kopf, bL/bR Beine (flex, knie, abd, rot), aL linker Arm (x, y, z, beuge), pl Fußspitze
HANG_KEYS = [   # Referenz arc_01/arc_02: Knie immer deutlich gebeugt (70-115°), Unterschenkel hängen, ein Knie höher,
                #  Füße leicht gekreuzt (rechtes Bein adduziert), leichte Hüftbeugung; linker Arm locker (Ellbogen 50-65°, Hand unter Schulter)
    (0.00, dict(lean=8, roll=6, yaw=-5, kn=-6, kr=12, bL=(42, 100, 4, 4), bR=(26, 84, -4, 6), aL=(0.55, -0.30, -0.35, 62), pl=26)),   # -1 hinten oben
    (0.25, dict(lean=-4, roll=5, yaw=-3, kn=-2, kr=11, bL=(18, 92, 3, 2), bR=(6, 80, -5, 4), aL=(0.60, -0.05, -0.50, 56), pl=30)),     # Absturz: Beine schleppen
    (0.50, dict(lean=-2, roll=4, yaw=0, kn=-4, kr=10, bL=(40, 76, 4, 2), bR=(24, 90, -5, 4), aL=(0.58, 0.12, -0.55, 50), pl=32)),      # Unterpunkt: Knie vor
    (0.75, dict(lean=10, roll=5, yaw=4, kn=-8, kr=11, bL=(62, 92, 5, 4), bR=(44, 100, -4, 6), aL=(0.55, 0.20, -0.40, 58), pl=28)),     # Aufschwung
    (1.00, dict(lean=16, roll=6, yaw=6, kn=-10, kr=12, bL=(84, 108, 6, 6), bR=(68, 116, -3, 8), aL=(0.50, 0.05, -0.15, 66), pl=24)),   # vorn oben
]
def _haengen(K, heben=24.0):
    _aus()
    rumpf(lean=K["lean"], roll=K["roll"], yaw=K["yaw"], kn=K["kn"], kr=K["kr"])
    seilarm(heben=heben)
    balance_arm(*K["aL"])
    for s in "LR": bein_w(s, *K["b" + s], plantar=K["pl"])
    finger_locker(FINGER_K); faust("R")
    am_seil()

def pose_hang(p):
    _haengen(_spline(p, HANG_KEYS))

# ---------------------------------------------------------------- Einholen
REEL_KEYS = [
    (0.00, dict(lean=-4, roll=3, yaw=-12, kn=-6, kr=10, bL=(70, 96, 6, 4), bR=(-6, 72, -2, 2), aL=(0.35, 0.60, -0.70, 40), pl=30)),
    (0.55, dict(lean=-2, roll=4, yaw=-10, kn=-8, kr=10, bL=(76, 100, 7, 4), bR=(-2, 78, -2, 2), aL=(0.42, 0.62, -0.62, 44), pl=30)),
    (1.00, dict(lean=14, roll=3, yaw=-4, kn=-14, kr=8, bL=(86, 76, 9, 6), bR=(80, 86, 7, 6), aL=(0.30, -0.65, 0.70, 22), pl=12)),
]
def pose_reel(p):
    K = _spline(p, REEL_KEYS); KB = _spline(max(0.0, p - 0.06), REEL_KEYS)       # Beine laufen leicht nach
    K["bL"], K["bR"] = KB["bL"], KB["bR"]
    _haengen(K, heben=28.0)

# ---------------------------------------------------------------- Lösen / Gleiten / Salto
REL_KEYS = [
    (0.00, dict(lean=12, roll=4, yaw=4, kn=-8, kr=8, bL=(66, 84, 8, 6), bR=(50, 96, 5, 6), aR=(-0.10, -0.12, 1.0, 12), aL=(0.60, 0.20, 0.20, 58), hR=18, hL=6, pl=24)),
    (0.30, dict(lean=-10, roll=0, yaw=0, kn=-10, kr=0, bL=(30, 76, 22, 10), bR=(6, 20, 18, 6), aR=(-0.85, -0.15, 0.42, 18), aL=(0.85, -0.15, 0.40, 20), hR=8, hL=8, pl=26)),
    (0.65, dict(lean=-7, roll=-2, yaw=-3, kn=-8, kr=-2, bL=(34, 82, 20, 10), bR=(10, 26, 17, 6), aR=(-0.82, -0.10, 0.52, 24), aL=(0.84, -0.20, 0.46, 22), hR=10, hL=10, pl=24)),
    (1.00, dict(lean=-10, roll=0, yaw=0, kn=-10, kr=0, bL=(30, 76, 22, 10), bR=(6, 20, 18, 6), aR=(-0.85, -0.15, 0.42, 18), aL=(0.85, -0.15, 0.40, 20), hR=8, hL=8, pl=26)),
]
def _flug(K, KA=None, KB=None):
    KA = KA or K; KB = KB or K
    _aus()
    rumpf(lean=K["lean"], roll=K["roll"], yaw=K["yaw"], kn=K["kn"], kr=K["kr"])
    schluessel("R", heben=KA["hR"], vor=2); schluessel("L", heben=KA["hL"], vor=2)
    arm("R", KA["aR"][:3], KA["aR"][3], (-0.35, 0.25, -0.10)); arm("L", KA["aL"][:3], KA["aL"][3], (0.35, 0.25, -0.10))
    hand_zu("R", (1.0, 0.0, -0.4)); hand_zu("L", (0.0, 0.2, -1.0), staerke=0.8)
    for s in "LR": bein_w(s, *KB["b" + s], plantar=KB["pl"])
    finger_locker(FINGER_K * 1.2); faust("R")

def pose_release(p):
    _flug(_spline(p, REL_KEYS), _spline(max(0.0, p - 0.03), REL_KEYS), _spline(max(0.0, p - 0.07), REL_KEYS))

TUCK = dict(lean=34, roll=0, yaw=0, kn=22, kr=0, bL=(112, 138, 10, 6), bR=(108, 138, 10, 6), aR=(-0.25, -0.75, -0.30, 70), aL=(0.25, -0.75, -0.30, 70), hR=4, hL=4, pl=30)
STERN = REL_KEYS[1][1]
FLIP_KEYS = [(0.0, dict(REL_KEYS[0][1])), (0.16, dict(TUCK)), (0.70, dict(TUCK)), (0.88, dict(STERN)), (1.0, dict(STERN))]
def pose_flip(p):
    K = _spline(p, FLIP_KEYS); KA = _spline(max(0.0, p - 0.03), FLIP_KEYS); KB = _spline(max(0.0, p - 0.05), FLIP_KEYS)
    _flug(K, KA, KB)
    if 0.12 < p < 0.80:                                                  # Hände an die Schienbeine
        tuck_w = smooth((p - 0.12) / 0.08) * (1 - smooth((p - 0.70) / 0.10))
        for s in "LR":
            sg = 1 if s == "L" else -1
            Kp = _ww("shin." + s); Ap = _ww("shin." + s, "tail")
            frei = _ww("hand." + s)
            ziel = (Kp.lerp(Ap, 0.35) + Vector((sg * 0.05, -0.06, 0))).lerp(frei, 1 - tuck_w) if tuck_w < 1 else Kp.lerp(Ap, 0.35) + Vector((sg * 0.05, -0.06, 0))
            arm_auf(s, ziel, (sg * 0.35, 0.1, -0.2))
        faust("R"); _upd()
    phi = 360.0 * smooth((p - 0.10) / 0.72)
    koerper_drehen(Matrix.Rotation(math.radians(phi), 3, 'X'), schwerpunkt())

# ---------------------------------------------------------------- Landung / Abrollen (Boden z = 0)
def _bodenfuesse(fL, fR, flach=1.0, pl=0.0):
    for s, (x, y, z) in (("L", fL), ("R", fR)):
        sg = 1 if s == "L" else -1
        bein_auf(s, (sg * x * k, y * k, z * k + ankle[s].z), pol_dir=(sg * 0.35, -1, 0.2), plantar=pl, flach=flach)

LAND_KEYS = [   # off (x, y, z) Beckenverschiebung, fL/fR Knöchel (seitlich, vor/zurück, Höhe), aL/aR Armrichtung + Beuge
    (0.00, dict(lean=6, roll=0, yaw=0, off=(0, 0, 0.06), kn=-6, fL=(0.13, -0.10, 0.10), fR=(0.12, 0.04, 0.05), aL=(0.70, -0.30, 0.35, 30), aR=(-0.70, 0.0, 0.40, 30), fl=0.4, hand=0.0)),
    (0.16, dict(lean=24, roll=0, yaw=4, off=(0, 0.02, -0.26), kn=-18, fL=(0.13, -0.12, 0.0), fR=(0.12, 0.06, 0.0), aL=(0.40, -0.70, -0.25, 30), aR=(-0.62, 0.42, -0.10, 32), fl=1.0, hand=0.3)),
    (0.36, dict(lean=50, roll=-3, yaw=6, off=(0, 0.06, -0.50), kn=-38, fL=(0.13, -0.12, 0.0), fR=(0.12, 0.08, 0.0), aL=(0.30, -0.70, -0.60, 20), aR=(-0.55, 0.50, -0.30, 30), fl=1.0, hand=1.0)),
    (0.65, dict(lean=26, roll=-1, yaw=3, off=(0, 0.02, -0.30), kn=-20, fL=(0.13, -0.12, 0.0), fR=(0.12, 0.08, 0.0), aL=(0.35, -0.55, -0.70, 40), aR=(-0.55, 0.25, -0.40, 40), fl=1.0, hand=0.0)),
    (1.00, dict(lean=8, roll=0, yaw=0, off=(0, 0.0, -0.06), kn=-6, fL=(0.12, -0.08, 0.0), fR=(0.12, 0.05, 0.0), aL=(0.20, -0.10, -1.0, 25), aR=(-0.20, -0.10, -1.0, 25), fl=1.0, hand=0.0)),
]
def pose_land(p):
    K = _spline(p, LAND_KEYS); KA = _spline(max(0.0, p - 0.04), LAND_KEYS)
    _aus()
    rumpf(lean=K["lean"], roll=K["roll"], yaw=K["yaw"], off=K["off"], kn=K["kn"])
    _bodenfuesse(K["fL"], K["fR"], flach=K["fl"])
    schluessel("L", heben=4, vor=8); schluessel("R", heben=8, vor=2)
    arm("L", KA["aL"][:3], KA["aL"][3], (0.30, 0.25, -0.20)); arm("R", KA["aR"][:3], KA["aR"][3], (-0.35, 0.25, -0.15))
    if K["hand"] > 0.01:                                                 # linke Hand stützt vor dem linken Fuß am Boden
        S = _ww("upper_arm.L"); frei = _ww("hand.L")
        boden = Vector((0.20 * k, -0.34 * k, 0.04))
        d = boden - S; L_ = (L_up["L"] + L_fo["L"]) * 0.995
        if d.length > L_: boden = S + d.normalized() * L_
        arm_auf("L", frei.lerp(boden, K["hand"]), (0.35, 0.30, 0.0))
        hand_zu("L", (0.0, 0.0, -1.0), staerke=K["hand"])
    hand_zu("R", (1.0, 0.0, 0.0))
    finger_locker(FINGER_K); faust("R")

ROLL_KEYS = [(0.0, dict(LAND_KEYS[1][1])), (0.14, dict(LAND_KEYS[2][1])), (0.82, dict(LAND_KEYS[2][1])), (1.0, dict(LAND_KEYS[3][1]))]
def pose_roll(p):
    if p <= 0.14 or p >= 0.86:
        pose_land(0.16 + 0.2 * smooth(p / 0.14) if p <= 0.14 else 0.36 + 0.3 * smooth((p - 0.86) / 0.14)); return
    # gehockt über die rechte Schulter: Drehachse schräg (Links-Achse 25° gegiert), Drehpunkt ~0,42 m über dem Boden
    q = (p - 0.14) / 0.72
    _aus()
    tw = math.sin(math.pi * q)
    rumpf(lean=34 + 6 * tw, roll=-8 * tw, yaw=8, kn=26)
    for s in "LR": bein_w(s, 108, 136, 8, 6, plantar=30)
    schluessel("R", heben=6, vor=14); schluessel("L", heben=4, vor=14)
    arm("R", (-0.35, -0.70, -0.35), 70, (-0.35, 0.10, -0.20)); arm("L", (0.30, -0.70, -0.30), 70, (0.35, 0.10, -0.20))
    finger_locker(FINGER_K); faust("R")
    ax = Matrix.Rotation(math.radians(25), 3, 'Z') @ Vector((1, 0, 0))
    C = schwerpunkt(); piv = Vector((C.x, C.y, 0.42 * k))
    koerper_drehen(Matrix.Identity(3), Vector(), piv - C)
    koerper_drehen(Matrix.Rotation(math.radians(360.0 * smooth(q)), 3, ax), piv)

# ---------------------------------------------------------------- Hochziehen über die Dachkante
def _kante(dx, dy=0.04, dz=0.03):
    return KANTE * 1.0 + Vector((dx, dy, dz))
LEDGE_KEYS = [  # off Becken (x, y, z), lean, Füße (x, y, z) im Figurrahmen, hL Griff links 0..1, pl/fl Fuß, auf = Hände los
    (0.00, dict(off=(0, 0.08, -0.02), lean=-4, kn=-14, fL=(0.12, -0.10, 0.36), fR=(-0.10, 0.02, 0.24), hL=0.0, pl=30, fl=0.0, auf=0.0)),
    (0.12, dict(off=(0, 0.09, 0.00), lean=-2, kn=-16, fL=(0.12, -0.12, 0.40), fR=(-0.11, -0.10, 0.34), hL=1.0, pl=30, fl=0.0, auf=0.0)),
    (0.40, dict(off=(0, 0.09, 0.46), lean=6, kn=-8, fL=(0.12, -0.13, 0.92), fR=(-0.11, -0.06, 0.62), hL=1.0, pl=26, fl=0.0, auf=0.0)),
    (0.58, dict(off=(0, -0.02, 0.86), lean=34, kn=8, fL=(0.12, -0.12, 1.28), fR=(-0.11, -0.02, 1.02), hL=1.0, pl=24, fl=0.0, auf=0.0)),
    (0.76, dict(off=(0, -0.24, 1.25), lean=42, kn=12, fL=(0.12, -0.14, 1.62), fR=(-0.10, -0.36, 1.98), hL=1.0, pl=10, fl=0.6, auf=0.0)),
    (0.90, dict(off=(0, -0.44, 1.70), lean=22, kn=0, fL=(0.12, -0.42, 1.98), fR=(-0.10, -0.50, 1.98), hL=1.0, pl=0, fl=1.0, auf=0.7)),
    (1.00, dict(off=(0, -0.56, 1.95), lean=6, kn=-4, fL=(0.11, -0.54, 1.98), fR=(-0.11, -0.60, 1.98), hL=1.0, pl=0, fl=1.0, auf=1.0)),
]
def pose_ledge(p):
    K = _spline(p, LEDGE_KEYS); KB = _spline(max(0.0, p - 0.05), LEDGE_KEYS)
    _aus()
    rumpf(lean=K["lean"], kn=K["kn"], off=K["off"])
    zR = _kante(-0.20); zL = _kante(0.20)
    for s, z in (("R", zR), ("L", zL)):
        sg = 1 if s == "L" else -1
        frei = _ww("upper_arm." + s) + Vector((sg * 0.12, -0.35, 0.40)) * k
        haengend = _ww("upper_arm." + s) + Vector((sg * 0.12, -0.05, -0.55)) * k
        g = K["hL"] if s == "L" else 1.0
        ziel = frei.lerp(z, g).lerp(haengend, K["auf"])
        schluessel(s, heben=22 * (1 - smooth(p / 0.6)) + 4, vor=6)
        S = _ww("upper_arm." + s); d = ziel - S; L_ = (L_up[s] + L_fo[s]) * 0.995
        if d.length > L_: ziel = S + d.normalized() * L_
        arm_auf(s, ziel, (sg * 0.35, 0.35, -0.10))
        hand_zu(s, (0.0, 0.25, -1.0) if K["auf"] < 0.5 else (-sg * 1.0, 0.0, 0.0), staerke=0.9)
    for s in "LR":
        sg = 1 if s == "L" else -1
        x, y, z = KB["f" + s]; bein_auf(s, (x * k, y, z + ankle[s].z), pol_dir=(sg * 0.2, -1, 0.3), plantar=KB["pl"], flach=KB["fl"])
    finger_locker(FINGER_K)
    if K["auf"] < 0.5:
        for s in "LR": faust(s, 0.75)
    else: faust("R")

def _mit_upd(f):
    def g(p): f(p); _upd()
    return g

GRAPPLER = {"g_aim": pose_aim, "g_fire": pose_fire, "g_hang": pose_hang, "g_reel": pose_reel, "g_release": pose_release,
            "g_flip": pose_flip, "g_land": pose_land, "g_roll": pose_roll, "g_ledge": pose_ledge}
BEWEGUNG.update({k_: _mit_upd(f_) for k_, f_ in GRAPPLER.items()})
# Bilder: Clip-Länge so, dass das Spiel die Zeit aus dem Zustand setzt; Hang/Reel/Ledge sind Parameter-Clips (0..1 = Parameter).
# Aufnahme mit Bild f/frames -> letzte Pose bei p = 1 (aufnehmen nimmt frames+1 Bilder, p = f/frames außer dem letzten).
GRAPPLER_CLIPS = [("g_aim", "_GrappleAim", 48), ("g_fire", "_GrappleFire", 8), ("g_hang", "_GrappleHang", 40),
                  ("g_reel", "_GrappleReel", 24), ("g_release", "_GrappleRelease", 29), ("g_flip", "_GrappleFlip", 22),
                  ("g_land", "_GrappleLand", 17), ("g_roll", "_GrappleRoll", 26), ("g_ledge", "_GrappleLedge", 38)]

# Echte Aufnahmen für Hang/Land/Roll (CMU-Mocap, grappler_mocap.py); --ohne_grappler_mocap = nur Schlüsselposen
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else SKRIPTE, "grappler_mocap.py"), encoding="utf-8").read(), globals())

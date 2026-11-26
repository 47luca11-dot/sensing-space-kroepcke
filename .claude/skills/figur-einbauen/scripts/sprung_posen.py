# Bewegungs-Clips für Sprung und Geländer (wird von gang.py / gang_bv12.py per exec im selben Namensraum geladen und nutzt
# deren Hilfen: rot_um_gelenk, E, bein, arm_ziel, set_empty, T_foot/P_knee/T_hand/P_elb, hip, k, REST, MW, finger_locker ...).
# Blick der Figur: -Y, links: +X, oben: +Z. Längen mit k (Körpergröße / 1,8 m) skaliert.
#
# <id>_Jump      Laufsprung wie in Third-Person-Shootern (PUBG/Arc Raiders): kurzes Einfedern, Absprung vom linken Bein,
#                rechtes Knie treibt nach vorn oben, Arme gegengleich; Flug mit Schwungbein vorn und angewinkeltem Sprungbein
#                hinten; Landung auf dem rechten Fuß, Knie federt ab, linkes Bein schwingt durch in den Lauf.
#                Das Spiel spielt den Clip NICHT linear ab, sondern setzt die Zeit aus dem Sprungzustand:
#                0.00-0.20 Absprung (Ausholen + Abstoß), 0.20-0.72 Flug (aus der Steiggeschwindigkeit), 0.72-1.00 Landung.
# <id>_RailSit_R / _L   Sitzen auf dem Handlauf (Treppe rechts / links vom Rohr): Gesäß auf dem Rohr, Oberschenkel schräg nach
#                vorn-unten zur Treppenseite, Knie gebeugt, Unterschenkel hängen; Oberkörper leicht zurück und zur Treppe gedreht;
#                hintere Hand greift das Rohr hinter der Hüfte, vordere Hand liegt vorn auf dem Rohr. 2 s Schleife mit kleinem Wackeln.
# <id>_RailHop_R / _L   Aufspringen aufs Rohr (0,45 s): aus dem Laufschritt beidbeinig abspringen, Hüfte dreht ein, Knie anziehen,
#                Hände greifen, endet in der Sitzpose.
import math
from mathutils import Vector, Matrix

def _key(p, keys):
    """stückweise glatt interpolieren: keys = [(p, dict), ...] -> dict"""
    if p <= keys[0][0]: return dict(keys[0][1])
    for (p0, a), (p1, b) in zip(keys[:-1], keys[1:]):
        if p <= p1:
            t = smooth((p - p0) / max(1e-6, p1 - p0)); out = {}
            for kk in a:
                va, vb = a[kk], b.get(kk, a[kk])
                out[kk] = tuple(lerp(x, y, t) for x, y in zip(va, vb)) if isinstance(va, tuple) else lerp(va, vb, t)
            return out
    return dict(keys[-1][1])

# Fuß: (vor [m*k], hoehe [m*k], kipp [Grad]); Arm: (schwung, beuge, abd); Becken: bob [m*k], lean, yaw, roll [Grad]
JUMP_KEYS = [   # Flug gestreckter: Schwungknie ~45° vorn, Sprungbein leicht gebeugt hinten, Rumpf aufrecht (kein "Knien in der Luft")
    (0.00, dict(bob=-0.05, lean=9, yaw=6, roll=0, fL=(0.04, 0.0, 0), fR=(-0.38, 0.22, -35), aL=(-32, 80, 10), aR=(34, 86, 10), sp=4)),
    (0.10, dict(bob=-0.075, lean=11, yaw=4, roll=-2, fL=(-0.06, 0.0, -4), fR=(0.04, 0.30, -12), aL=(-42, 78, 12), aR=(46, 84, 10), sp=4)),
    (0.20, dict(bob=0.02, lean=8, yaw=-4, roll=-3, fL=(-0.42, 0.05, -55), fR=(0.30, 0.36, 4), aL=(58, 74, 12), aR=(-44, 78, 14), sp=2)),
    (0.38, dict(bob=0.035, lean=4, yaw=-5, roll=-1, fL=(-0.30, 0.17, -32), fR=(0.30, 0.30, 6), aL=(44, 72, 20), aR=(-24, 72, 22), sp=0)),
    (0.55, dict(bob=0.025, lean=3, yaw=-2, roll=0, fL=(-0.08, 0.20, -18), fR=(0.30, 0.12, 10), aL=(24, 66, 24), aR=(-2, 66, 26), sp=0)),
    (0.72, dict(bob=-0.03, lean=6, yaw=0, roll=1, fL=(-0.18, 0.20, -26), fR=(0.22, 0.0, 12), aL=(12, 70, 20), aR=(12, 70, 22), sp=2)),
    (0.82, dict(bob=-0.085, lean=11, yaw=2, roll=2, fL=(0.04, 0.18, -10), fR=(0.06, 0.0, 0), aL=(-8, 78, 14), aR=(26, 80, 14), sp=5)),
    (1.00, dict(bob=-0.05, lean=9, yaw=-6, roll=0, fL=(0.26, 0.28, -6), fR=(-0.12, 0.0, -12), aL=(34, 86, 10), aR=(-32, 80, 10), sp=4)),
]

# ACHTUNG Vorzeichen: E(pitch=+) aus gang.py kippt den Rumpf in Wahrheit nach HINTEN (Rotation(-pitch, 'X') bringt +Z nach +Y,
# die Figur schaut aber nach -Y). Alle Clips hier sind mit "+ = nach vorn" entworfen -> _EV dreht das Vorzeichen um.
# (Vorher: Schleichen/Sprung mit Rücklage, Rutschen/Geländer nach vorn gekippt – bei allen Figuren.)
def _EV(pitch=0.0, roll=0.0, yaw=0.0):
    return E(pitch=-pitch, roll=roll, yaw=yaw)

def _koerper(bob, lean, yaw, roll, sp, sway=0.0):
    rot_um_gelenk("spine", _EV(pitch=lean * 0.45, roll=roll, yaw=yaw), Vector((sway, 0, bob * k)))
    rot_um_gelenk("spine.001", _EV(pitch=lean * 0.25 + sp * 0.4, roll=-roll * 0.5, yaw=-yaw * 0.5))
    rot_um_gelenk("spine.002", _EV(pitch=lean * 0.15 + sp * 0.4, yaw=-yaw * 0.4))
    rot_um_gelenk("spine.003", _EV(pitch=sp * 0.2, yaw=-yaw * 0.3, roll=-roll * 0.3))
    for n, anteil in (("spine.004", 0.4), ("spine.005", 0.5), ("spine.006", 0.8)):     # Blick bleibt nach vorn stabil
        Mcur = (MW @ rig.pose.bones[n].matrix).to_3x3().normalized(); Mrest = REST[n].to_3x3().normalized()
        rot_um_gelenk(n, Quaternion().slerp((Mrest @ Mcur.inverted()).to_quaternion(), anteil).to_matrix())

def _beine(fL, fR, knie_vor=0.8):
    for s, (v, h, kp) in (("L", fL), ("R", fR)):
        sg = 1 if s == "L" else -1
        loc, R = bein(s, v * k, h * k, kp, 0.08 * k)
        # Reichweite: Fuß nicht weiter als 99,8 % Beinlänge von der Hüfte (sonst überstreckt / IK springt)
        hp = W("thigh." + s); d = loc - hp
        if d.length > 0.998 * LEG: loc = hp + d.normalized() * 0.998 * LEG
        set_empty(T_foot[s], loc, R)
        set_empty(P_knee[s], Vector((sg * 0.12 * k + hp.x, hp.y - knie_vor * k, (hp.z + loc.z) * 0.5)))

def _ellbogen_pol(s, aus=0.14, rueck=0.35, ab=0.28):
    """Ellbogen zeigt nach hinten-unten und nur wenig nach außen (arm_ziel-Pol 0,25 außen -> abgespreizte Ellbogen)."""
    sg = 1 if s == "L" else -1
    return W("upper_arm." + s) + Vector((sg * aus, rueck, -ab)) * k

def _arme(aL, aR):
    for s, (sw, be, ab) in (("L", aL), ("R", aR)):
        tgt, _ = arm_ziel(s, sw, be, abd=ab); set_empty(T_hand[s], tgt); set_empty(P_elb[s], _ellbogen_pol(s))

# ---------------------------------------------------------------- Zwei-Knochen-IK (analytisch)
# Blenders IK-Löser beugt Knie/Ellbogen in die Richtung, in die sie in der Ruhepose minimal geknickt sind. Bei den Scan-Skeletten
# ist das zufällig (bv9: linkes Knie 1 cm nach hinten, rechtes 2,5 cm nach außen) -> in der Hocke knickten die Knie nach hinten bzw.
# zur Seite (X-Beine, verdrehte Figur). Hier wird jede Kette exakt gelöst: Knie/Ellbogen liegen in der Ebene Gelenk-Ziel-Pol,
# Scharnierachse = lokale X-Achse (Rigify), Drall wie in der Ruhepose. Die Fußdrehung kommt weiter aus COPY_ROTATION.
def _senkrecht(v, u):
    w = v - u * v.dot(u)
    return w.normalized() if w.length > 1e-6 else None

_IKK = {}
for _s in "LR":
    for _art, _o, _u, _hilf in (("leg", "thigh.", "shin.", Vector((0, -1, 0))), ("arm", "upper_arm.", "forearm.", Vector((0, 1, 0)))):
        _Lo, _Lu = rig.data.bones[_o + _s].length, rig.data.bones[_u + _s].length
        _h = REST[_o + _s].translation; _m = REST[_u + _s].translation
        _e = _m + REST[_u + _s].to_3x3().normalized().col[1] * _Lu
        _ax = (_e - _h).normalized(); _b = _senkrecht(_hilf, _ax)
        _sg = 1.0 if _ax.cross(_b).dot(REST[_o + _s].to_3x3().normalized().col[0]) >= 0 else -1.0
        _IKK[_art + _s] = (_o + _s, _u + _s, _Lo, _Lu, _sg)

def _ik2(key, ziel, pol):
    oben, unten, Lo, Lu, sg = _IKK[key]
    IK[key].mute = True
    bpy.context.view_layer.update()
    H = (MW @ rig.pose.bones[oben].matrix).translation.copy()
    d = ziel - H; u = d.normalized()
    dist = min(max(d.length, abs(Lo - Lu) + 1e-4), 0.999 * (Lo + Lu))
    b = _senkrecht(pol - H, u) or _senkrecht(Vector((0, -1, 0)), u)
    a = (Lo * Lo - Lu * Lu + dist * dist) / (2 * dist); hh = math.sqrt(max(0.0, Lo * Lo - a * a))
    K = H + u * a + b * hh; Z = H + u * dist
    n = u.cross(b) * sg                                               # Scharnier (lokal X)
    for name, kopf, spitze in ((oben, H, K), (unten, K, Z)):
        y = (spitze - kopf).normalized(); x = (n - y * n.dot(y)).normalized(); z = x.cross(y)
        M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = kopf
        rig.pose.bones[name].matrix = MWi @ M
        bpy.context.view_layer.update()

def ik_anwenden():
    for s in "LR":
        _ik2("leg" + s, T_foot[s].location.copy(), P_knee[s].location.copy())
        _ik2("arm" + s, T_hand[s].location.copy(), P_elb[s].location.copy())

def pose_sprung(p):
    for c in ALLE_C: c.mute = False
    K = _key(p, JUMP_KEYS)
    _koerper(K["bob"], K["lean"], K["yaw"], K["roll"], K["sp"])
    bpy.context.view_layer.update()
    _beine(K["fL"], K["fR"])
    bpy.context.view_layer.update()
    _arme(K["aL"], K["aR"])
    finger_locker(FINGER_K)

# ---------------------------------------------------------------- Geländer
# Rohrlage relativ zur Figur in der Sitzpose (Treppe rechts = seite +1): Gesäß auf dem Rohr. Im Spiel liegt die Wurzel (Füße)
# 0,60 m unter dem Rohr und ist 0,5 rad zur Treppe gedreht; das Rohr verläuft unter dem Gesäß schräg nach vorn-unten.
SITZ_HUEFTE = 0.72          # Höhe des Hüftgelenks über der Wurzel (m); Rohr-Oberkante 0,60 m über der Wurzel
ROHR_QUER = 0.12            # Rohr liegt so weit zur Rohrseite (weg von der Treppe) neben der Körpermitte -> unter der Gesäßhälfte
ROHR_NEIG = math.radians(30)  # Treppenneigung: Rohr fällt nach vorn

def _rohr(y):
    """Rohrpunkt (Rohrseite +X) bei Abstand y nach hinten (+) / vorn (-) von der Hüfte, Figur schaut entlang des Rohrs"""
    return 0.60 + y * math.tan(ROHR_NEIG)

def _sitz(seite, wack, griff_h=1.0):
    sg = seite                                                    # +1: Treppe rechts (-X), Rohr links (+X)
    bob = SITZ_HUEFTE - hip["L"].z
    # Becken leicht zur Rohrseite gekippt, Rumpf zurückgelehnt und etwas zur Treppe gedreht (rechts = negatives yaw)
    _koerper(bob / k, -9 + wack * 5, yaw=-sg * 14, roll=sg * 5 + wack * 6, sp=-3)
    bpy.context.view_layer.update()
    # Beine hängen beide zur Treppenseite: Oberschenkel schräg nach vorn-unten, Knie ~70°, Füße frei über den Stufen
    for s in "LR":
        hp = W("thigh." + s); treppe = (s == "R") == (sg > 0)
        seit = -sg * (0.13 if treppe else 0.08) * k                 # beide Beine parallel zur Treppenseite (nicht überkreuzt)
        loc = Vector((hp.x + seit, hp.y - (0.40 if treppe else 0.37) * k, hp.z - (0.56 if treppe else 0.53) * k))
        R = Matrix.Rotation(math.radians(20), 3, 'X') @ foot_rest_rot[s]
        set_empty(T_foot[s], loc, R)
        set_empty(P_knee[s], Vector((hp.x + seit, hp.y - 0.9 * k, hp.z)))
    bpy.context.view_layer.update()
    # Hände: Rohrseite greift hinter der Hüfte, Treppenseite vorn auf dem Rohr
    for s in "LR":
        rohrseite = (s == "L") == (sg > 0)
        if rohrseite: tgt = Vector((sg * (ROHR_QUER + 0.03), 0.30 * k, _rohr(0.30 * k) + 0.04))
        else:         tgt = arm_ziel(s, 28, 38, abd=42)[0]           # vordere Hand: seitlich raus zur Balance (Rohr vorn ist im Sitzen nicht erreichbar)
        free = arm_ziel(s, 30, 60, abd=25)[0]
        tgt = free.lerp(tgt, griff_h)
        sgs = 1 if s == "L" else -1
        set_empty(T_hand[s], tgt); set_empty(P_elb[s], W("upper_arm." + s) + Vector((sgs * 0.35, 0.30, -0.10)) * k)
    finger_locker(FINGER_K * 1.4)

def pose_rail(p, seite):
    for c in ALLE_C: c.mute = False
    wack = 0.35 * math.sin(2 * math.pi * p) + 0.15 * math.sin(4 * math.pi * p + 1.1)
    _sitz(seite, wack * 0.5)

def pose_railhop(p, seite):
    """0..0.35 Ausholen (Hocke, Arme zurück), 0.35..0.7 Absprung + Eindrehen, 0.7..1 Ankommen in der Sitzpose"""
    for c in ALLE_C: c.mute = False
    if p < 0.7:
        K = _key(p, [
            (0.00, dict(bob=-0.05, lean=9, yaw=0, roll=0, fL=(0.10, 0.0, 0), fR=(-0.30, 0.15, -30), aL=(-20, 70, 10), aR=(30, 80, 10), sp=4)),
            (0.35, dict(bob=-0.16, lean=20, yaw=seite * 10, roll=0, fL=(0.02, 0.0, 0), fR=(0.02, 0.0, 0), aL=(-45, 40, 15), aR=(-45, 40, 15), sp=8)),
            (0.70, dict(bob=0.05, lean=4, yaw=seite * 30, roll=seite * 6, fL=(0.20, 0.40, 10), fR=(0.20, 0.40, 10), aL=(40, 50, 25), aR=(40, 50, 25), sp=0)),
        ])
        _koerper(K["bob"], K["lean"], K["yaw"], K["roll"], K["sp"]); bpy.context.view_layer.update()
        _beine(K["fL"], K["fR"]); bpy.context.view_layer.update(); _arme(K["aL"], K["aR"]); finger_locker(FINGER_K)
    else:
        _sitz(seite, 0.0, griff_h=smooth((p - 0.7) / 0.3))

# ---------------------------------------------------------------- Boden-Rutschen (PUBG-Slide)
def pose_slide(p):
    """Führungsbein (L) lang nach vorn, Ferse am Boden, Zehen hoch; rechtes Bein untergeschlagen; Oberkörper zurückgelehnt,
    rechte Hand stützt hinten am Boden, linker Arm vorn zur Balance. Kleine Schleife (Rutschen wackelt leicht)."""
    for c in ALLE_C: c.mute = False
    w = math.sin(2 * math.pi * p)
    bob = 0.36 - hip["L"].z                                       # Hüfte ~36 cm über dem Boden
    _koerper(bob / k, -24 + 2 * w, yaw=14, roll=-6, sp=-6)
    bpy.context.view_layer.update()
    hpL, hpR = W("thigh.L"), W("thigh.R")
    # Führungsbein L: fast gestreckt nach vorn, Ferse am Boden
    locL = Vector((hpL.x + 0.02, hpL.y - 0.78 * k, 0.07 * k))
    set_empty(T_foot["L"], locL, Matrix.Rotation(math.radians(-28), 3, 'X') @ foot_rest_rot["L"])
    set_empty(P_knee["L"], Vector((hpL.x + 0.05, hpL.y - 0.4 * k, hpL.z + 0.6 * k)))
    # rechtes Bein untergeschlagen: Knie zur Seite am Boden, Fuß unter/hinter der Hüfte
    locR = Vector((hpR.x - 0.10 * k, hpR.y + 0.05 * k, 0.08 * k))
    set_empty(T_foot["R"], locR, Matrix.Rotation(math.radians(40), 3, 'Y') @ foot_rest_rot["R"])
    set_empty(P_knee["R"], Vector((hpR.x - 0.6 * k, hpR.y - 0.5 * k, 0.1 * k)))
    bpy.context.view_layer.update()
    # Arme: rechte Hand hinten am Boden, linker Arm vorn/seitlich
    set_empty(T_hand["R"], Vector((hpR.x - 0.22 * k, hpR.y + 0.32 * k, 0.06 * k)))
    set_empty(P_elb["R"], W("upper_arm.R") + Vector((-0.35, 0.25, 0.1)) * k)
    tgt, _ = arm_ziel("L", 38 + 4 * w, 45, abd=28); set_empty(T_hand["L"], tgt); set_empty(P_elb["L"], _ellbogen_pol("L", aus=0.25))
    finger_locker(FINGER_K)

# ---------------------------------------------------------------- Schleichen (geduckter Gang wie PUBG-Crouch-Walk)
def pose_sneak(p):
    """Gehzyklus (gehen) mit ~25 cm tieferem Becken, Oberkörper ~20° vor, kürzere Schritte, Arme angewinkelt vor dem Körper.
    Phase wie Walk (linke Ferse bei p=0) -> das Spiel spielt ihn mit derselben Phase wie Gehen."""
    for c in ALLE_C: c.mute = False
    sg2 = 2 * math.pi * p
    _koerper(-0.25 + 0.012 * math.cos(2 * sg2), 18, yaw=4.0 * math.cos(sg2), roll=2.0 * math.sin(sg2), sp=6)
    bpy.context.view_layer.update()
    for s in "LR":
        sgn = 1 if s == "L" else -1
        pos, h, kipp, seit = gehen(p, s)
        loc, R = bein(s, pos * 0.78, h * 0.9, kipp * 0.6, seit * 1.15)
        hp = W("thigh." + s); d = loc - hp
        if d.length > 0.998 * LEG: loc = hp + d.normalized() * 0.998 * LEG
        set_empty(T_foot[s], loc, R)
        set_empty(P_knee[s], Vector((sgn * 0.14 * k + hp.x * 0.0 + hp.x, hp.y - 0.8 * k, (hp.z + loc.z) * 0.5)))
    bpy.context.view_layer.update()
    for s in "LR":
        ph = math.cos(sg2) * (-1 if s == "L" else 1)
        tgt, _ = arm_ziel(s, 28 + 8 * ph, 78, abd=10, innen=0.06 * k); set_empty(T_hand[s], tgt); set_empty(P_elb[s], _ellbogen_pol(s, aus=0.10, rueck=0.30, ab=0.32))
    finger_locker(FINGER_K)

# ---------------------------------------------------------------- Hocke im Stand (Schleichen ohne Tempo, niedrige Deckung)
def pose_crouch(p):
    """Geduckt stehen: Becken ~27 cm tiefer, Füße schulterbreit und flach (links etwas vor), Knie über den Zehen,
    Rumpf ~16° vor, Unterarme locker vor dem Körper. Ruhige Atmung, 2-s-Schleife."""
    for c in ALLE_C: c.mute = False
    br = math.sin(2 * math.pi * p)
    _koerper(-0.27 + 0.006 * br, 16 + 0.6 * br, yaw=3, roll=0, sp=5)
    bpy.context.view_layer.update()
    for s in "LR":
        sgn = 1 if s == "L" else -1
        loc, R = bein(s, (0.07 if s == "L" else -0.05) * k, 0.0, 0.0, 0.125 * k)
        hp = W("thigh." + s); d = loc - hp
        if d.length > 0.998 * LEG: loc = hp + d.normalized() * 0.998 * LEG
        set_empty(T_foot[s], loc, R)
        set_empty(P_knee[s], Vector((hp.x + sgn * 0.12 * k, hp.y - 0.8 * k, (hp.z + loc.z) * 0.5)))
    bpy.context.view_layer.update()
    for s in "LR":
        tgt, _ = arm_ziel(s, 24 + 1.5 * br, 72, abd=12, innen=0.06 * k); set_empty(T_hand[s], tgt); set_empty(P_elb[s], _ellbogen_pol(s, aus=0.10, rueck=0.30, ab=0.32))
    finger_locker(FINGER_K)

def _mit_ik(f):
    def g(p):
        f(p); ik_anwenden()
    return g

BEWEGUNG = {k_: _mit_ik(f_) for k_, f_ in {"sneak": pose_sneak, "crouch": pose_crouch, "slide": pose_slide, "jump": pose_sprung,
            "rail_R": lambda p: pose_rail(p, 1), "rail_L": lambda p: pose_rail(p, -1),
            "railhop_R": lambda p: pose_railhop(p, 1), "railhop_L": lambda p: pose_railhop(p, -1)}.items()}
BEWEGUNG_CLIPS = [("jump", "_Jump", 30), ("slide", "_Slide", 30), ("sneak", "_Sneak", 32), ("crouch", "_Crouch", 48),
                  ("railhop_R", "_RailHop_R", 14), ("railhop_L", "_RailHop_L", 14),
                  ("rail_R", "_RailSit_R", 48), ("rail_L", "_RailSit_L", 48)]

# ---------------------------------------------------------------- Stand (Idle/Kopfneigen) mit derselben IK
# Vorher lief der Stand über Blenders IK -> Knie knickten wie die Ruhepose (bv9: links ~18° nach HINTEN, rechts ~19° nach AUSSEN =
# O-Bein, Oberschenkel verdreht -> Beule am Gesäß). Jetzt: Becken so weit anheben, dass das stärker gebeugte Knie nur ~6° gebeugt ist,
# Knie zeigen nach vorn, Ellbogen nach hinten (locker hängende Arme).
def idle_ik(beuge=6.0):
    bpy.context.view_layer.update()
    rise = 0.0
    for s in "LR":
        _, _, Lo, Lu, _ = _IKK["leg" + s]
        ds = math.sqrt(Lo * Lo + Lu * Lu + 2 * Lo * Lu * math.cos(math.radians(beuge)))
        hp = (MW @ rig.pose.bones["thigh." + s].matrix).translation; f = T_foot[s].location
        dxy2 = (hp.x - f.x) ** 2 + (hp.y - f.y) ** 2
        rise = max(rise, math.sqrt(max(0.0, ds * ds - dxy2)) - (hp.z - f.z))
    if rise > 1e-4:
        rot_um_gelenk("spine", Matrix.Identity(3), Vector((0, 0, rise)))
        for s in "LR":
            T_hand[s].location.z += rise; P_knee[s].location.z += rise
    for s in "LR":
        set_empty(P_elb[s], _ellbogen_pol(s, aus=0.10, rueck=0.35, ab=0.0))
    ik_anwenden()
    return rise

# Lenker, Konsole, Gabel, Bremshebel, Daumengas
PIV = {}
neu('Schaft_unten', 'Lenker', rot([(.0375, 0), (.0405, .003), (.0405, .100), (.0385, .112), (.030, .116)], 64, MA(.588)), 'GRUEN', .001, 2)
neu('Schaft', 'Lenker', rot([(.0292, 0), (.0292, .45), (.0285, .452)], 72, MA(.690)), 'GRUEN', .0006, 1)
neu('Schelle', 'Lenker', rot([(.0290, 0), (.0335, .0015), (.0335, .038), (.0290, .0395)], 64, MA(.742)), 'KUNST', .0008, 2)
Mz = MA(.762)
for s in (1, -1): neu('Schelle_Reflektor', 'Lenker', loft([[Mz @ Vector((x * .9, s * y, z)) for x, z in rrect(.024, .026, .005, 4)] for y in (.031, .0352)]), 'L_REFW', .0006, 1)
neu('Schelle_Block', 'Lenker', loft([[Mz @ Vector((-.030 - d, y, z)) for y, z in rrect(.040, .032, .005, 4)] for d in (0, .014)]), 'KUNST', .002, 3)
for dz in (.02, .052, .084):
    for s in (1, -1): schraube('Lenker', MA(.588 + dz) @ RZ(s * 125) @ TR((.0402, 0, 0)) @ RY(90), .0048, .0025)
schraube('Lenker', MA(.82) @ RZ(60) @ TR((.0290, 0, 0)) @ RY(90), .0035, .002)
MH = MA(1.045)
neu('Haken', 'Lenker', loft([[MH @ Vector((d, y, z + dz)) for y, z in rrect(b, h, .006, 4)] for d, b, h, dz in ((-.026, .022, .036, 0), (-.034, .020, .034, 0), (-.046, .018, .020, -.006), (-.058, .018, .030, .004), (-.064, .016, .028, .008))]), 'KUNST', .0015, 2)
# ---------- Konsole: Querkoerper mit Buckel zum Fahrer
LZ = 1.150; LX = .232
def kq(y):
    a2 = (abs(y) / .155) ** 2
    return .0385 - .014 * a2, LZ + .010 - .012 * a2, LX + .040 - .016 * a2 - .006 * a2 * a2, LX - .040 + .016 * a2 - .050 * math.exp(-(y / .046) ** 4)
YK = [-.158, -.150, -.13, -.105, -.085, -.066, -.054, -.044, -.030, -.012, .012, .030, .044, .054, .066, .085, .105, .13, .150, .158]
secs = []
for y in YK:
    h, z0, xv, xh = kq(y); e = 1.0 if abs(y) < .155 else .86; cx = (xv + xh) / 2; bx = (xv - xh) / 2 * e; h *= e; P = []
    for i in range(28):
        a = 2 * math.pi * i / 28; c, s = math.cos(a), math.sin(a)
        X = cx + bx * math.copysign(abs(c) ** .42, c); Z = h * math.copysign(abs(s) ** (.55 if s > 0 else .42), s)
        if s > 0: Z *= 1 - .22 * max(0, c) ** 2
        P.append((X, y, z0 + Z - .12 * max(0, LX - .030 - X)))                       # Buckel faellt zum Fahrer leicht ab
    secs.append(P)
neu('Konsole', 'Lenker', loft(secs), 'KUNST', sub=1)
secs = []
for y in YK[2:-2]:
    h, z0, xv, xh = kq(y); P = []
    for i in range(28):
        a = 2 * math.pi * i / 28; c, s = math.cos(a), math.sin(a)
        P.append(((xv + xh) / 2 + ((xv - xh) / 2 + .0018) * math.copysign(abs(c) ** .42, c), y, z0 - h + .004 + .013 * math.copysign(abs(s) ** .5, s) - .12 * max(0, LX - .030 - xh) * (c < 0)))
    secs.append(P)
neu('Konsole_Unterschale', 'Lenker', loft(secs), 'GRUEN', sub=1)
neu('Vorbau', 'Lenker', loft([[MA(1.085) @ Vector((x * e + dx, y * e2, z)) for x, y in rrect(.064, .064, .030, 7)] for z, e, e2, dx in ((-.030, .96, .96, 0), (-.022, 1.0, 1.0, 0), (.0, 1.06, 1.12, -.002), (.020, 1.2, 1.35, -.004), (.036, 1.3, 1.6, -.006))]), 'GRUEN', .0015, 2, 40)
# ---------- Display, Status, QR
def oben(x, y):                                # Hoehe der fertigen Konsole per Strahl
    dg = bpy.context.evaluated_depsgraph_get(); o = next(q for q in TEILE['Lenker'] if q.name.startswith('Konsole') and 'Unter' not in q.name).evaluated_get(dg)
    ok, p, n, i = o.ray_cast(Vector((x, y, 1.5)), Vector((0, 0, -1))); return p, n
def auf(x, y, dz=0):
    p, n = oben(x, y); u = Vector((1, 0, 0)); u = (u - n * u.dot(n)).normalized(); v = n.cross(u)
    return Matrix(((u.x, v.x, n.x, p.x + n.x * dz), (u.y, v.y, n.y, p.y + n.y * dz), (u.z, v.z, n.z, p.z + n.z * dz), (0, 0, 0, 1)))
DM = auf(LX - .046, 0)
neu('Display_Rahmen', 'Lenker', loft([[DM @ Vector((x * e, y * e, z)) for x, y in rrect(.058, .064, .009, 6)] for z, e in ((-.012, 1), (.0016, 1), (.0024, .97))]), 'GLANZ', .0003, 1)
neu('Display', 'Lenker', loft([[DM @ Vector((x, y, z)) for x, y in rrect(.046, .054, .003, 4)] for z in (.0010, .0030)]), 'DISPLAY')
M = auf(LX + .006, 0)
neu('Status_LED', 'Lenker', loft([[M @ Vector((x * e, y * e, z)) for x, y in rrect(.010, .018, .0049, 6)] for z, e in ((-.006, 1), (.0015, 1), (.0035, .8))]), 'L_STATUS', .0005, 2)
M = auf(LX - .004, .080)
neu('QR', 'Lenker', loft([[M @ Vector((x, y, z)) for x, y in rrect(.034, .046, .005, 4)] for z in (-.008, .0020)]), 'GLANZ')
neu('QR_Feld', 'Lenker', loft([[M @ Vector((x, y, z)) for x, y in rrect(.027, .027, .001, 3)] for z in (.0010, .0023)]), 'AUFKL')
for s in (1, -1): schraube('Lenker', M @ TR((0, s * .0195, .0018)), .0020, .0009)
for s in (1, -1): schraube('Lenker', auf(LX - .002, s * .122, -.0005), .0042, .0018)
# Frontlicht
FM = TR((LX + .0375, 0, LZ + .004))
neu('Frontlicht_Gehaeuse', 'Lenker', loft([[FM @ Vector((x0, y * e, z * e)) for y, z in rrect(.056, .046, .016, 7)] for x0, e in ((-.020, 1), (.0045, 1), (.0065, .94))]), 'GLANZ', .0006, 2)
neu('Frontlicht', 'Lenker', loft([[FM @ Vector((x0, y * e, z * e + .001)) for y, z in rrect(.040, .030, .012, 7)] for x0, e in ((.0045, 1), (.0078, 1), (.0095, .86))]), 'L_FRONT')
# ---------- Stange, Griffe, Blinker, Bremsen
def stange(y):
    a = max(0, abs(y) - .12); return Vector((LX - a * .20, y, LZ + a * .04))
def SM(y, s):                                  # lokale Z = nach aussen entlang der Stange
    d = (stange(y + s * .01) - stange(y)).normalized(); return TR(stange(y)) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
for s in (1, -1):
    neu('Stange', 'Lenker', rohr([stange(s * y) for y in (.11, .15, .20, .26, .30)], .0112, 24, 5), 'GLANZ')
    M = SM(s * .196, s); pr = [(.0108, 0), (.0178, .0012), (.0178, .006), (.0160, .008)]
    for i in range(22): z = .011 + i * .0046; pr += [(.0160, z), (.0166, z + .0009), (.0166, z + .0027), (.0160, z + .0036)]
    neu('Griff', 'Lenker', rot(pr + [(.0165, .114), (.0172, .1172)], 40, M), 'GRIFF')
    neu('Griffende', 'Lenker', rot([(.0160, .116), (.0176, .119), (.0176, .134), (.0160, .139), (.008, .1405), (0, .1405)], 40, M), 'KUNST', .0006, 2)
    neu('Blinker_V', 'Lenker', ring([(.0168, .1215), (.0181, .1222), (.0181, .1308), (.0168, .1315)], 40, M), 'L_BLINKL' if s > 0 else 'L_BLINKR')
    neu('Bremsschelle', 'Lenker', rot([(.0108, 0), (.0160, .001), (.0160, .017), (.0108, .018)], 36, SM(s * .172, s)), 'STAHL')
    bp = stange(s * .180) + Vector((.026, 0, -.008)); PIV['Bremse_L' if s > 0 else 'Bremse_R'] = bp.copy()
    neu('Bremsbock', 'Lenker', loft([[bp + Vector((x - .004, y, z)) for x, y in rrect(.036, .020, .006, 4)] for z in (-.0095, .0095)]), 'STAHL', .0012, 2)
    neu('Bremskabel', 'Lenker', rohr([bp + Vector((.004, -s * .008, 0)), bp + Vector((.014, -s * .030, -.004)), Vector((LX + .044, s * .115, LZ - .022)), Vector((LX + .032, s * .080, LZ - .036)), Vector((LX + .012, s * .050, LZ - .034))], .0026, 10), 'KABEL')
    q = [bp + Vector((.006, 0, 0)), bp + Vector((.016, s * .018, -.001)), bp + Vector((.020, s * .045, -.003)), bp + Vector((.015, s * .080, -.004)), bp + Vector((.013, s * .104, -.004)), bp + Vector((.017, s * .116, -.004))]
    L = spline(q, 6); secs = []
    for i, p in enumerate(L):
        T = (L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]).normalized(); N = Vector((0, 0, 1)); B = T.cross(N).normalized(); f = i / (len(L) - 1)
        secs.append([p + B * u + N * v for u, v in rrect(.0095 - .002 * f, .013 - .003 * math.sin(f * 3), .0038, 4)])
    teil = 'Bremse_L' if s > 0 else 'Bremse_R'
    neu('Hebel', teil, loft(secs), 'STAHL', .0006, 1)
    neu('Hebelkugel', teil, rot([(0, -.0062)] + [(.0062 * math.cos(math.radians(g)), .0062 * math.sin(math.radians(g))) for g in range(-75, 76, 15)] + [(0, .0062)], 20, TR(L[-1])), 'STAHL')
    neu('Hebelbolzen', teil, rot([(.0035, -.011), (.0035, .011)], 16, TR(bp + Vector((.004, 0, 0)))), 'ALU')
M = SM(.150, 1)
neu('Schalter_Blinker', 'Lenker', loft([[M @ Vector((x * e - .004, y * e, z)) for x, y in rrect(.036, .036, .008, 5)] for z, e in ((-.002, .96), (0, 1), (.018, 1), (.020, .96))]), 'KUNST', .001, 2)
Mk = TR(stange(.159) + Vector((-.0215, 0, .007))) @ RY(-80)
neu('Taste_Blinker', 'Lenker', loft([[Mk @ Vector((x * e, y * e, z)) for x, y in rrect(.012, .014, .003, 4)] for z, e in ((-.005, 1), (.0025, 1), (.0032, .9))]), 'GRIFF', .0004, 2)
Mk = TR(stange(.159) + Vector((-.0205, 0, -.009))) @ RY(-100)
neu('Taste_Hupe', 'Lenker', rot([(.0055, -.006), (.0055, .0025), (.0045, .0032), (0, .0032)], 24, Mk), 'ALU', .0003, 2)
neu('Gas_Gehaeuse', 'Lenker', rot([(.0108, -.002), (.0185, 0), (.0195, .003), (.0195, .017), (.0185, .020), (.0108, .022)], 40, SM(-.150, -1)), 'KUNST')
gp = stange(-.160); PIV['Gas'] = gp.copy()
def gasp(x, z, vx, vz, w, t): return [gp + Vector((x + vx * v, u, z + vz * v)) for u, v in rrect(w, t, t * .35, 3)]
neu('Gashebel', 'Gas', loft([gasp(-.014, -.010, .6, -.8, .014, .006), gasp(-.026, -.016, .4, -.92, .015, .006), gasp(-.038, -.018, .05, -1, .018, .0055), gasp(-.050, -.014, -.3, -.95, .017, .005)]), 'GRIFF', .001, 2)
# ---------- Gabel
neu('Gabelschaft', 'Lenker', rot([(.020, 0), (.020, .050)], 40, MA(.360)), 'STAHL')
MKr = MA(.356)
neu('Gabelkrone', 'Lenker', loft([[MKr @ Vector((x * e, y * e, z)) for x, y in rrect(.046, .156, .021, 7)] for z, e in ((0, .97), (.002, 1), (.024, 1), (.026, .97))]), 'GLANZ', .0012, 2)
neu('Gabelkrone_Nabe', 'Lenker', rot([(.030, 0), (.033, .002), (.033, .008), (.028, .012)], 48, MA(.380)), 'GLANZ', .0008, 2)
for s in (1, -1):
    M = MKr @ TR((0, s * .060, 0))
    neu('Standrohr', 'Lenker', rot([(.0100, -.085), (.0100, .027)], 32, M), 'ALU')
    neu('Gabelkappe', 'Lenker', rot([(.0135, .025), (.0135, .030), (.0110, .033), (0, .033)], 32, M), 'STAHL', .0006, 2)
    neu('Tauchrohr', 'Gabel', rot([(.0104, -.050), (.0150, -.0495), (.0160, -.046), (.0160, -.058), (.0142, -.062), (.0142, -.180), (.0125, -.191), (0, -.193)] if False else [(.0104, -.046), (.0160, -.047), (.0160, -.058), (.0142, -.062), (.0142, -.180), (.0125, -.191), (0, -.193)], 36, M), 'GLANZ', .0006, 2)
    neu('Staubkappe', 'Gabel', rot([(.0150, -.048), (.0150, -.044), (.0130, -.038), (.0104, -.036)], 36, M), 'GUMMI')
    neu('Ausfallende_V', 'Gabel', loft([[(XV - .006 + x, s * y, RV + .012 + z) for x, z in rrect(.042, .056, .014, 6)] for y in (.052, .064)]), 'GLANZ', .0015, 2)
    neu('Achsmutter_V', 'Gabel', rot([(.0105, -.002), (.0105, .007), (.0085, .0085), (.005, .0085), (.005, .012), (.0035, .0135), (0, .0135)], 6, TR((XV, s * .064, RV)) @ RX(-90 * s)), 'ALU', .0006, 2)
    neu('Schutzblech_Strebe', 'Gabel', loft([[MA(.262) @ Vector((x, s * y, z)) for x, z in rrect(.020, .030, .004, 3)] for y in (.034, .052)]), 'KUNST', .001, 2)
neu('Achse_V', 'Gabel', rot([(.006, -.062), (.006, .062)], 20, TR((XV, 0, RV)) @ YAX), 'STAHL')
A = []
for i in range(45):                            # Schutzblech
    t = i / 44; ang = math.radians(40 + 152 * t); b = .046 * (1 - .25 * max(0, (t - .85) / .15) ** 2 - .30 * max(0, (.12 - t) / .12) ** 2); P = []
    for k in range(9): v = -1 + k / 4; P.append((RV + .0165 - .012 * abs(v) ** 3, v * b))
    for k in range(8, -1, -1): v = -1 + k / 4; P.append((RV + .0140 - .012 * abs(v) ** 3, v * (b - .002)))
    A.append([(XV + r * math.cos(ang), y, RV + r * math.sin(ang)) for r, y in P])
neu('Schutzblech_V', 'Gabel', loft(A), 'KUNST')
neu('Bremskabel_V', 'Gabel', rohr([MA(.335) @ Vector((-.016, .045, 0)), MA(.30) @ Vector((-.024, .078, 0)), Vector((.418, .084, .24)), Vector((.410, .078, .18)), Vector((.404, .046, .158))], .0026, 10), 'KABEL')
neu('Bremsanker_V', 'Gabel', loft([[(x, y, z) for x, z in ((.400, .150), (.400, .164), (.452, .168), (.452, .146))] for y in (.0335, .0385)]), 'STAHL', .001, 2)

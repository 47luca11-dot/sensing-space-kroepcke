# Rahmen: Deck, Heck, Hals, Steuerrohr, Staender (wird aus a_modell.py ausgefuehrt)
def deckb(x):                                  # halbe Breite ueber Laenge
    if x > 0.16: t = (x - 0.16) / 0.063; return 0.102 - 0.022 * t * t
    if x < -0.30: t = (-0.30 - x) / 0.27; return 0.102 - 0.018 * t * t
    return 0.102
XS = [0.223, 0.215, 0.20, 0.18, 0.15, 0.10, 0.0, -0.10, -0.20, -0.30, -0.36, -0.41, -0.46, -0.51, -0.545, -0.565]
def unten(x):
    if x < -0.40: t = (-0.40 - x) / 0.165; return 0.082 + 0.068 * t ** 1.15
    if x > 0.19: t = (x - 0.19) / 0.033; return 0.082 + 0.012 * t * t
    return 0.082
secs = []
for x in XS:
    w = deckb(x); u = unten(x); o_ = 0.158; h = o_ - u; r = min(0.014, h * .4)
    P = [(w, o_), (w, u + r)] + [(w - r + r * math.cos(math.radians(g)), u + r - r * math.sin(math.radians(g))) for g in (30, 60, 90)]
    P += [(-y, z) for y, z in reversed(P)]; secs.append([(x, y, z) for y, z in P])
wanne = neu('Deck_Wanne', 'Rahmen', loft(secs), 'GRUEN', 0.0025)
secs = []
for x in [0.235, 0.228] + XS[1:] + [-0.572]:
    w = deckb(max(-0.565, min(0.223, x))) + 0.003 - (0.010 if x > 0.23 or x < -0.57 else 0)
    secs.append([(x, w, 0.157), (x, w, 0.178), (x, w - 0.006, 0.184), (x, -w + 0.006, 0.184), (x, -w, 0.178), (x, -w, 0.157)])
drahmen = neu('Deck_Rahmen', 'Rahmen', loft(secs), 'KUNST', 0.002)
P = rrect(0.415, 0.184, 0.018, 6); neu('Deck_Matte', 'Rahmen', loft([[(x - 0.095, y, 0.1835) for x, y in P], [(x - 0.095, y, 0.1862) for x, y in P]]), 'MATTE', 0.0008, 2)
def ip(x, T):                                  # kubisch-weiche Interpolation (monoton genug)
    for (x0, y0), (x1, y1) in zip(T, T[1:]):
        if x0 >= x >= x1: f = (x0 - x) / (x0 - x1); return y0 + (y1 - y0) * f
    return T[-1][1]
ZP = spline([(-.312, 0, .1855), (-.330, 0, .205), (-.346, 0, .240), (-.364, 0, .271), (-.395, 0, .2855), (-.45, 0, .2885), (-.50, 0, .2865), (-.535, 0, .2785), (-.553, 0, .256), (-.563, 0, .205)], 5)
ZP = [(p.x, p.z) for p in ZP]; secs = []
for x, z1 in ZP:
    wb = .083 - .004 * max(0, (-.40 - x) / .16) - .010 * max(0, (x + .335) / .023) ** 2; tw = .70 - .03 * max(0, (-.45 - x) / .1); H = z1 - .181; P = []
    for i in range(33):
        a = math.pi * i / 32; c, q = math.cos(a), math.sin(a); z = H * abs(q) ** .38
        P.append((math.copysign(abs(c) ** .38, c) * wb * (1 - (1 - tw) * (z / .107) ** 1.15), .181 + z))
    secs.append([(x, y, z) for y, z in P])
hoecker = neu('Heck_Hoecker', 'Rahmen', loft(secs), 'KUNST', 0.0015, 2, 40)
schnitt(hoecker, neu('W', 'tmp', loft([[(x - .455, y, z) for x, y in rrect(.095 - e, .060 - e, .014, 5)] for z, e in ((.2785, .012), (.300, 0))]), 'KUNST'))
P = rrect(.079, .044, .012, 5); neu('Heck_Deckel', 'Rahmen', loft([[(x - .455, y, .276) for x, y in P], [(x - .455, y, .2820) for x, y in P]]), 'GLANZ', .001, 2)
for o in (wanne, drahmen, hoecker):            # Radhaus
    schnitt(o, neu('W', 'tmp', rot([(RH + .013, -.046), (RH + .013, .046)], 64, TR((XH, 0, RH)) @ YAX), 'KUNST'))
    schnitt(o, neu('W', 'tmp', kasten(2 * (RH + .0128), .0919, .14, TR((XH, 0, RH - .07))), 'KUNST'))
A = []
for i in range(25):                            # Spritzschutz innen
    a = math.radians(-4 + 188 * i / 24); r1, r2 = RH + .0105, RH + .0135
    A.append([(XH + r * math.cos(a), y, RH + r * math.sin(a)) for r, y in ((r1, -.0465), (r1, .0465), (r2, .0465), (r2, -.0465))])
neu('Heck_Spritzschutz', 'Rahmen', loft(A), 'KUNST')
for s in (1, -1):
    P = rrect(.075, .05, .012, 5); neu('Heck_Aufnahme', 'Rahmen', loft([[(XH + x + .012, s * .037, RH + z + .012) for x, z in P], [(XH + x + .012, s * .0475, RH + z + .012) for x, z in P]]), 'STAHL', .0015, 2)
    neu('Heck_Mutter', 'Rahmen', rot([(.0105, -.002), (.0105, .007), (.0085, .0085), (.005, .0085), (.005, .013), (.0035, .0145), (0, .0145)], 6, TR((XH, s * deckb(XH), RH + .018)) @ RX(-90 * s)), 'ALU', .0006, 2)
    for x, z in ((-.375, .105), (-.517, .148)): schraube('Rahmen', TR((x, s * deckb(x), z)) @ RX(-90 * s), .0065, .003)
    for x in (.14, -.06, -.26): schraube('Rahmen', TR((x, s * (deckb(x) + .003), .168)) @ RX(-90 * s), .004, .002)
# Ruecklicht, Kennzeichen, Blinker hinten
M = TR((-.563, 0, .243)) @ RY(2)
neu('Ruecklicht_Rahmen', 'Rahmen', loft([[M @ Vector((x0, y, z)) for y, z in rrect(.095, .024, .008, 5)] for x0 in (.012, -.002)]), 'GLANZ', .0012, 2)
neu('Ruecklicht', 'Rahmen', loft([[M @ Vector((x0, y * e, z * e)) for y, z in rrect(.085, .016, .006, 5)] for x0, e in ((.004, 1), (-.0045, 1), (-.0065, .95))]), 'L_RUECK')
M = TR((-.570, 0, .176)) @ RY(-10)
neu('Kennz_Halter', 'Rahmen', loft([[M @ Vector((x0, y, z)) for y, z in rrect(.062, .075, .004, 3)] for x0 in (.0, -.0035)]), 'KUNST', .0008, 2)
neu('Kennz_Arm', 'Rahmen', kasten(.032, .045, .012, TR((-.562, 0, .208))), 'KUNST', .002, 2)
neu('Kennzeichen', 'Rahmen', loft([[M @ Vector((x0, y, z)) for y, z in rrect(.0525, .065, .003, 3)] for x0 in (-.0030, -.0046)]), 'SCHILD')
for s in (1, -1):
    M = TR((-.546, s * .066, .232)) @ RZ(s * 14)
    neu('Blinker_H', 'Rahmen', loft([[M @ Vector((x0, y, z)) for y, z in rrect(.010, .022, .0049, 6)] for x0 in (.014, -.009, -.0115)]), 'L_BLINKL' if s > 0 else 'L_BLINKR')
# Hals (schraeger Akkukasten)
H0 = Vector((.285, 0, .600)); H1 = Vector((.155, 0, .178)); hax = (H1 - H0).normalized(); quer = Vector((-hax.z, 0, hax.x))     # zeigt nach vorn
secs = []
for t, e in ((-.02, .72), (-.012, .88), (.0, .97), (.015, 1), (1.03, 1)):
    tt = max(0, t); dv, dh, b, r = .030 + .014 * tt, (.0270 + .0135 * tt), .060 + .048 * tt, .014
    c = H0.lerp(H1, t) + quer * (dv - dh) / 2; secs.append([c + quer * u + Vector((0, v, 0)) for u, v in rrect((dv + dh) * e, b * e, r * e, 6)])
neu('Hals', 'Rahmen', loft(secs), 'KUNST', .0025, 3, 30)
def hinten(t): return .0278 + .0135 * t
V_ = [[H0.lerp(H1, t) - quer * (hinten(t) + d) + Vector((0, y * (.050 + .036 * t), 0)) for t, y in ((.08, .42), (.10, .5), (.90, .5), (.92, .42), (.92, -.42), (.90, -.5), (.10, -.5), (.08, -.42))] for d in (-.006, .0026)]
neu('Hals_Klappe', 'Rahmen', loft(V_), 'GLANZ', .0012, 2)
for t in (.16, .84): schraube('Rahmen', TR(H0.lerp(H1, t) - quer * (hinten(t) + .0026)) @ Vector((0, 0, 1)).rotation_difference(-quer).to_matrix().to_4x4(), .0045, .002)
neu('Hals_Sockel', 'Rahmen', loft([[(x * (1 - e) + .165, y * (1 - e), z) for x, y in rrect(.145, .128, .03, 6)] for z, e in ((.180, 0), (.190, .02), (.206, .16))]), 'KUNST', .003, 3)
for s in (1, -1):                              # Seitenreflektoren
    c = H0.lerp(H1, .52); y0 = .0425
    for nm, a, b, d, m in (('Refl_Rahmen', .038, .078, .0022, 'GLANZ'), ('Reflektor', .027, .066, .0038, 'L_REFL')):
        neu(nm, 'Rahmen', loft([[c + quer * u * e - hax * v * e + Vector((0, s * y, 0)) for u, v in rrect(a, b, a * .49, 8)] for y, e in ((y0 - .004, 1), (y0 + d, 1), (y0 + d + .0008, .94))]), m)
neu('Steuerrohr', 'Rahmen', rot([(.0285, 0), (.0315, .003), (.0315, .018), (.0295, .022), (.0295, .165), (.0315, .170), (.0315, .186), (.0285, .190)], 64, MA(.395)), 'GLANZ', .0008, 2)
for z in (.401, .418, .560): neu('Lagerring', 'Rahmen', ring([(.029, 0), (.0335, .001), (.0335, .006), (.029, .007)], 64, MA(z)), 'STAHL')
neu('Steuerrohr_Steg', 'Rahmen', loft([[am(z) + Vector((-.018 - d, y, 0)) for y, d in ((.022, 0), (.022, .036), (-.022, .036), (-.022, 0))] for z in (.42, .585)]), 'KUNST', .003, 2)
for dy in (.010, .019):                        # Kabelbogen Steuerrohr -> Hals
    neu('Kabel_Hals', 'Rahmen', rohr([am(.405) + Vector((-.022, dy, 0)), am(.385) + Vector((-.040, dy + .016, 0)), Vector((.272, dy + .020, .345)), Vector((.240, dy + .010, .300)), Vector((.215, dy, .270))], .0028, 10), 'KABEL')
# Staender
SP = Vector((.232, 0, .098))
neu('Staender_Bock', 'Rahmen', kasten(.05, .096, .034, TR((.212, 0, .104))), 'STAHL', .004, 3)
for s in (1, -1): neu('Staender_Lager', 'Rahmen', rot([(.013, 0), (.013, .012), (.010, .014), (0, .014)], 28, TR(SP + Vector((0, s * .050, 0))) @ RX(-90 * s)), 'STAHL', .0008, 2)
for s in (1, -1):
    neu('Staender_Bein', 'Staender', rohr([SP + Vector((0, s * .046, 0)), SP + Vector((.010, s * .058, -.030)), SP + Vector((.016, s * .080, -.066)), SP + Vector((.010, s * .092, -.087)), SP + Vector((-.020, s * .095, -.0905)), SP + Vector((-.050, s * .095, -.0905))], [.0075, .0075, .007, .007, .0070, .0065], 14), 'STAHL')
    neu('Staender_Fuss', 'Staender', rohr([SP + Vector((-.044, s * .095, -.0905)), SP + Vector((-.054, s * .095, -.0905))], .0078, 14, 2), 'GUMMI')
neu('Staender_Quer', 'Staender', rohr([SP + Vector((0, -.049, 0)), SP, SP + Vector((0, .049, 0))], .009, 18, 6), 'STAHL')
neu('Staender_Feder', 'Staender', rohr([SP + Vector((-.016 + .0045 * math.cos(k * 1.2566), .020 + .0045 * math.sin(k * 1.2566), -.004 - k * .00055)) for k in range(70)], .0008, 6, 2), 'ALU')

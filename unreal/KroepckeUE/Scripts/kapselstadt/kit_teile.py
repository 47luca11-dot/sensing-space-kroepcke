"""Die Module der Kapselstadt. Dach-Teile: Ursprung Mitte unten, Vorderseite (Luke/Tür) +X.
Fassaden-Teile (E_*, V_Konsole, V_Rohre, V_KabelWand, V_Leiter): Ursprung an der Wand, +X zeigt auf die Straße."""
from kit_basis import *


def kufen(t, lx, ly, h=.09):
    for y in (-ly / 2 + .18, ly / 2 - .18): t.box((0, y, h / 2), (lx, .12, h), ROST, .01, .03)


def serie(seed, offen):
    """Serienkapsel: gerundete Schale mit Bandagen; die Mietkapsel des Konzerns, jahrelang geflickt"""
    t = T(seed); r = t.r; kufen(t, 3.1, 1.6); L, B, H, z0, e = 3.2, 1.64, 1.58, .09, .27

    def ring(x, s=1.0):
        a = []
        for cy, cz, w0 in ((B / 2 - e, H - e, 0), (-B / 2 + e, H - e, 90), (-B / 2 + e, e, 180), (B / 2 - e, e, 270)):
            for k in range(6): w = math.radians(w0 + 18 * k); a.append((x, (cy + e * cos(w)) * s, z0 + H / 2 + (cz + e * sin(w) - H / 2) * s))
        return a
    xs = [(-L / 2, .86, .8), (-L / 2 + .05, .95, 1), (-L / 2 + .12, 1, .3)]; nb = 5
    for k in range(nb + 1): x = -L / 2 + .2 + k * (L - .4) / nb; xs += [(x - .035, 1, 0), (x - .03, 1.02, .8), (x + .03, 1.02, .8), (x + .035, 1, 0)]
    xs += [(L / 2 - .12, 1, .3), (L / 2 - .05, .95, 1), (L / 2, .86, .8)]; t.loft([ring(x, s) for x, s, _ in xs], LACK, rr=[w for *_, w in xs])
    t.an((L / 2 - .01, 0, z0 + .8), 0); t.luke(); t.ab(); t.an((L / 2, .5, z0 + 1.3), 0); t.schild(.3, .075); t.ab()
    for sg in (1, -1):
        for k in range(3):
            t.an((-1.0 + k * .9 + r.uniform(-.1, .1), sg * B / 2, z0 + r.uniform(.55, 1.0)), 90 * sg); q = r.random()
            if q < .4 and offen: t.fenster(.62, .42, gitter=r.random() < .5, dach=r.random() < .6)
            elif q < .55: t.bullauge(.17)
            elif q < .8 or not offen: t.flicken(r.uniform(.25, .6), r.uniform(.2, .45))
            else: t.klima()
            t.ab()
        t.an((.1 * sg, sg * B / 2, z0 + .3), 90 * sg); t.leitung(2.2); t.ab()
    t.an((-.6, B / 2, z0 + 1.22), 90); t.schild(.9, .2); t.ab(); t.an((0, 0, z0 + H), 0); t.dreh(yaw=r.uniform(-5, 5), ort=(r.uniform(-.5, .5), 0, .01))
    if offen: t.wellen((0, -.8, .03), 1.5, 1.6, BLECH, liegend=True); t.box((-.5, .3, .13), (.5, .12, .12), HOLZ, .01, .02); t.box((.45, -.3, .13), (.3, .3, .14), ROST, .01, .02)
    else: t.box((0, 0, .12), (.7, .7, .24), BLECH, .02, .04); t.zyl((0, 0, .2), (0, 0, .34), .24, STAHL)
    t.ab(); t.wurm((-1.2, .3, .02), (1.3, -.5, .02), .02, -.06); t.ab(); t.wurm((-L / 2 + .1, B / 2, z0 + 1.25), (L / 2 - .2, B / 2 + .02, z0 + 1.2), .016, .12); return t


def container(seed, L, H=2.12, B=2.1):
    """abgeschnittener Seecontainer mit eingeschweißten Fenstern"""
    t = T(seed); r = t.r; kufen(t, L - .2, B); z0 = .09; q = .1; t.box((0, 0, z0 + H / 2), (L - .14, B - .14, H - .06), LACK, .01, .05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            t.box((sx * (L / 2 - q / 2), sy * (B / 2 - q / 2), z0 + H / 2), (q, q, H), LACK, .012, .03)
            for zz in (.05, H - .05): t.box((sx * (L / 2 - .07), sy * (B / 2 - .07), z0 + zz), (.17, .17, .12), STAHL, .015, .03)
        for zz in (q / 2, H - q / 2): t.box((sx * (L / 2 - q / 2), 0, z0 + zz), (q, B - 2 * q, q), LACK, .012, .03)
    for sy in (-1, 1):
        for zz in (q / 2, H - q / 2): t.box((0, sy * (B / 2 - q / 2), z0 + zz), (L - 2 * q, q, q), LACK, .012, .03)
        t.wellen((0, sy * (B / 2 - .06), z0 + q), L - 2 * q, H - 2 * q, LACK, "x", sg=sy)
    t.wellen((-L / 2 + .06, 0, z0 + q), B - 2 * q, H - 2 * q, LACK, "y", sg=-1); t.wellen((0, -B / 2 + .1, z0 + H - .03), L - .2, B - .2, BLECH, liegend=True, tief=.03)
    t.an((L / 2 - .05, 0, z0), 0); t.box((.0, 0, H / 2), (.03, B - .2, H - .2), LACK, .01, .05); t.dreh(ort=(.02, -.45, .1)); t.tuer(); t.ab(); t.dreh(ort=(.02, .5, 1.25)); t.fenster(.6, .6, sprosse=1, dach=True); t.ab(); t.dreh(ort=(.02, .5, .62)); t.schild(.6, .15); t.ab(); t.ab()
    for sy in (1, -1):
        for k in range(int(L / 1.5)):
            t.an((-L / 2 + .95 + k * 1.5 + r.uniform(-.15, .15), sy * (B / 2 - .02), z0 + 1.25), 90 * sy); p = r.random()
            if p < .5: t.fenster(.8, .62, sprosse=r.randint(0, 2), dach=r.random() < .5, gitter=r.random() < .4)
            elif p < .75: t.dreh(ort=(0, 0, -.35)); t.klima(); t.ab()
            else: t.flicken(.7, .6, BLECH); t.dreh(ort=(.02, .25, -.3)); t.flicken(.4, .35, ROST); t.ab()
            t.ab()
        t.an((0, sy * (B / 2 - .02), z0 + .3), 90 * sy); t.leitung(L - .5); t.ab(); t.wurm((-L / 2 + .2, sy * B / 2, z0 + H - .12), (L / 2 - .2, sy * B / 2, z0 + H - .2), .018, .14)
    t.an((-.4, B / 2, z0 + 1.8), 90); t.schild(1.1, .24); t.ab(); return t


def tank(seed):
    """umgebauter Kesseltank auf Sätteln, Mannloch als Tür"""
    t = T(seed); R, zc, n = .92, 1.03, 28; ring = lambda x, f: [(x, R * f * cos(2 * pi * k / n), zc + R * f * sin(2 * pi * k / n)) for k in range(n)]
    xs = [(-1.7, .35, .2), (-1.64, .62, 0), (-1.52, .85, 0), (-1.36, .985, 0), (-1.3, 1, .4)]; xs += [q for x in (-.65, 0, .65) for q in ((x - .04, 1, 0), (x - .03, 1.025, .9), (x + .03, 1.025, .9), (x + .04, 1, 0))] + [(1.3, 1, .4), (1.36, .985, 0), (1.52, .85, 0), (1.64, .62, 0), (1.7, .35, .2)]
    t.loft([ring(x, f) for x, f, _ in xs], LACK, rr=[w for *_, w in xs])
    for x in (-.95, .95): t.box((x, 0, .16), (.22, 1.5, .32), ROST, .015, .04); t.box((x, .62, .42), (.18, .22, .3), ROST, .015, .03); t.box((x, -.62, .42), (.18, .22, .3), ROST, .015, .03)
    t.zyl((1.5, 0, zc), (1.78, 0, zc), .52, STAHL, 22); t.an((1.78, 0, zc), 0); t.box((.03, 0, 0), (.05, .7, .7), LACK, .03, .06); t.dreh(ort=(.06, 0, .05)); t.bullauge(.16); t.ab(); t.ab()
    for sg, xx in ((1, (-.33, .33)), (-1, (-.33, .33, 1.0))):
        for x in xx: t.an((x, sg * (R - .005), zc + .1), 90 * sg); t.bullauge(.2); t.ab()
    t.an((-1.0, R * .99, zc + .1), 90); t.schild(.6, .14); t.ab(); t.box((0, 0, zc + R + .02), (2.4, .5, .04), STAHL, .006, .02)
    for x in (-1.1, 0, 1.1): t.zyl((x, .25, zc + R), (x, .25, zc + R + .55), .016, ROST, 6)
    t.zyl((-1.12, .25, zc + R + .55), (1.12, .25, zc + R + .55), .018, ROST, 6); t.zyl((-.9, -.1, zc + R), (-.9, -.1, zc + R + .5), .09, BLECH); t.zyl((-.9, -.1, zc + R + .5), (-.9, -.1, zc + R + .56), .15, BLECH)
    t.wurm((-1.2, -R, zc), (1.2, -R, zc - .1), .03, .2); return t


def wagen(seed):
    """Wohnwagen-Aufbau ohne Fahrgestell"""
    t = T(seed); L, B, H, z0 = 4.1, 2.0, 1.95, .16; kufen(t, 3.6, B, .16)
    k = [(-L / 2, .25), (-L / 2 + .1, .08), (-L / 2 + .3, 0), (L / 2 - .5, 0), (L / 2 - .1, .18), (L / 2, .5), (L / 2 - .05, 1.0), (L / 2 - .35, 1.6), (L / 2 - .7, 1.88), (L / 2 - 1.2, H), (-L / 2 + .6, H), (-L / 2 + .2, 1.85), (-L / 2 + .04, 1.6), (-L / 2 - .02, 1.0)]
    R = lambda y, f: [(x * f, y, z0 + H / 2 + (z - H / 2) * f) for x, z in k][::-1]
    t.loft([R(-B / 2, .95), R(-B / 2 + .05, .995), R(-B / 2 + .1, 1), R(B / 2 - .1, 1), R(B / 2 - .05, .995), R(B / 2, .95)], LACK, rr=[.5, 1, 0, 0, 1, .5])
    for sg in (1, -1):
        t.an((0, sg * B / 2, z0), 90 * sg); t.box((.01, 0, .62), (.02, 3.6, .05), STAHL, .004, .01); t.box((.01, 0, .74), (.016, 3.6, .1), BLECH, .004, .02)
        if sg > 0:
            t.dreh(ort=(.0, .75, .06)); t.tuer(.68, 1.6); t.ab(); t.dreh(ort=(.015, -.55, 1.25)); t.fenster(1.1, .6, sprosse=1); t.ab(); t.dreh(pitch=16, ort=(.0, .1, 1.83)); t.box((.6, 0, 0), (1.2, 2.9, .012), PLANE, .003, .05); t.ab()
            for y in (-1.3, 1.5): t.zyl((1.15, y, .0), (1.15, y, 1.5), .018, ROST, 6)
        else: t.dreh(ort=(.015, .8, 1.25)); t.fenster(1.0, .6, sprosse=1, gitter=True); t.ab(); t.dreh(ort=(.015, -.8, 1.2)); t.flicken(.9, .7, HOLZ); t.ab()
        t.ab()
    t.an((L / 2 - .2, 0, z0 + 1.3), 0); t.dreh(pitch=-26); t.fenster(1.3, .45, sprosse=2); t.ab(); t.ab(); t.box((-.4, .2, z0 + H + .08), (.6, .6, .16), BLECH, .03, .05)
    t.an((-.9, B / 2 + .01, z0 + .35), 90); t.schild(.6, .14); t.ab(); t.wurm((-1.4, -.3, z0 + H), (.9, -.6, z0 + H), .02, -.05); return t


def turm(seed):
    """zwei Kapseln hochkant im Stahlrahmen, mit Außenleiter"""
    t = T(seed); H = 3.85
    for x in (-1, 1):
        for y in (-1, 1): t.box((x * .92, y * .92, H / 2), (.11, .11, H), ROST, .012, .03)
    for zz in (.06, 1.95, H - .06):
        for s in (-1, 1): t.box((0, s * .92, zz), (1.74, .09, .1), ROST, .01, .03); t.box((s * .92, 0, zz), (.09, 1.74, .1), ROST, .01, .03)
    for z0, m in ((.12, LACK), (2.02, BLECH)):
        t.box((0, 0, z0 + .88), (1.72, 1.72, 1.74), m, .03, .06)
        for w, (dx, dy) in zip((0, 90, 180, 270), ((.86, 0), (0, .86), (-.86, 0), (0, -.86))):
            t.an((dx, dy, z0), w); q = t.r.random()
            if w == 0 and z0 < 1: t.tuer(.7, 1.55)
            elif q < .55: t.dreh(ort=(.01, 0, 1.05)); t.fenster(t.r.choice((.7, 1.0, 1.2)), .6, sprosse=t.r.randint(0, 2), dach=q < .25); t.ab()
            elif q < .75: t.dreh(ort=(0, .1, .9)); t.klima(); t.ab()
            else: t.dreh(ort=(0, 0, .9)); t.flicken(1.1, .9, HOLZ); t.ab(); t.dreh(ort=(.03, .3, .5)); t.flicken(.5, .4); t.ab()
            t.ab()
    for s in (-.2, .2): t.zyl((1.06, .62 + s, .1), (1.06, .62 + s, H + .7), .02, ROST, 6)
    for k in range(13): t.zyl((1.06, .42, .3 + k * .3), (1.06, .82, .3 + k * .3), .012, ROST, 5)
    t.wellen((0, -1.05, H + .02), 2.1, 2.1, BLECH, liegend=True); t.an((0, .98, 3.65), 90); t.schild(1.2, .26); t.ab(); t.wurm((-.9, .97, 3.7), (.9, .97, 2.0), .02, .3); return t


def plane_gitter(t, G, g1=.45, g2=.7):
    """Stoffbahn aus Punktgitter, beidseitig"""
    t.neu(); o = t.uo
    for x in range(len(G) - 1):
        for y in range(len(G[0]) - 1):
            q = [G[x][y], G[x + 1][y], G[x + 1][y + 1], G[x][y + 1]]; uv = [((x + a) * .35 + o[0], (y + b) * .35 + o[1]) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            t.fl(q, PLANE, uv, 0, g1, True); t.fl([tuple(np.array(p) - [.004, .004, .01]) for p in q[::-1]], PLANE, uv[::-1], 0, g2, True)


def selbstbau(seed, plane):
    """Eigenbau aus Resten: Holzrahmen, Bleche, Türen, Plane"""
    t = T(seed); r = t.r; L, B, H = 3.0, 2.2, 2.0
    for x in (-1, 0, 1):
        for y in (-1, 1): t.box((x * (L / 2 - .06), y * (B / 2 - .06), (H + .1 * x) / 2), (.1, .1, H + .12 * x), HOLZ, .01, .02)
    t.box((0, 0, .07), (L, B, .12), HOLZ, .01, .04); t.box((0, 0, H / 2 + .02), (L - .2, B - .2, H - .25), HOLZ, .01, .03)
    for yaw, w, ort in ((90, L, (0, B / 2, 0)), (-90, L, (0, -B / 2, 0)), (0, B, (L / 2, 0, 0)), (180, B, (-L / 2, 0, 0))):
        t.an(ort, yaw); y = -w / 2
        while y < w / 2 - .1:
            b = min(r.uniform(.5, 1.0), w / 2 - y); m = r.choice((BLECH, BLECH, LACK, ROST, HOLZ)); h = r.uniform(H - .35, H - .05); t.dreh(roll=r.uniform(-1.6, 1.6), ort=(r.uniform(0, .03), y + b / 2, .06))
            if m in (BLECH, ROST): t.wellen((-.02, 0, 0), b + .05, h, m)
            else: t.box((.0, 0, h / 2), (.03, b, h), m, .005, .05)
            t.ab(); y += b
        if yaw: t.dreh(ort=(.055, r.uniform(-.4, .4) * w / 3, 1.2)); t.fenster(r.choice((.6, .9)), .55, HOLZ, 1, gitter=r.random() < .4); t.ab()
        t.ab()
    t.an((L / 2 + .05, -.4, .1), 0); t.tuer(.75, 1.65); t.ab(); t.an((L / 2 + .06, .6, 1.5), 0); t.schild(.7, .16); t.ab()
    if plane:
        n = 9; plane_gitter(t, [[(x * 3.5 / (n - 1) - 1.75, y * 2.7 / (n - 1) - 1.35, H + .35 - .25 * abs(y - 4) / 4 - .05 * sin(x * 1.9 + y) ** 2 - (.22 if y in (0, n - 1) else 0)) for y in range(n)] for x in range(n)], .5, .9)
        for k in range(5): y = r.uniform(-.8, .8); t.zyl((-1.4 + k * .7, y, H + .36), (-1.2 + k * .7, y, H + .36), .12, GUMMI, 12)
    else:
        for k in range(3): t.dreh(pitch=-4, yaw=r.uniform(-4, 4), ort=(-1.1 + k * 1.05, 0, H + .1 + .02 * k)); t.wellen((0, -1.3, 0), 1.2, 2.6, r.choice((BLECH, ROST)), liegend=True); t.ab()
        for k in range(4): t.box((r.uniform(-1.2, 1.2), r.uniform(-.9, .9), H + .24), (.24, .14, .12), ROST, .01, .02)
    t.zyl((-.9, .6, H), (-.9, .6, H + .9), .07, BLECH, 10); t.zyl((-.9, .6, H + .9), (-.9, .6, H + .97), .13, BLECH, 10); return t


def ipe(t, a, b, hh=.18, bb=.1, mat=ROST):
    a, b = np.array(a, float), np.array(b, float); m = (a + b) / 2; d = b - a; L = float(np.linalg.norm(d)); t.dreh(yaw=math.degrees(math.atan2(d[1], d[0])), pitch=-math.degrees(math.asin(d[2] / L)), ort=m)
    t.box((0, 0, hh / 2 - .006), (L, bb, .012), mat, .003, .02); t.box((0, 0, -hh / 2 + .006), (L, bb, .012), mat, .003, .02); t.box((0, 0, 0), (L, .009, hh - .02), mat, .002, .02); t.ab()


def erker(seed, W, D, H):
    """Fassadenkapsel mit schräger Unterseite und Streben"""
    t = T(seed); r = t.r; s0 = .5; m = (D / 2, H / 2); k = [(0, 0), (D * .55, 0), (D, s0), (D, H - .22), (D - .22, H), (0, H)]
    ring = lambda y, f=1.0: [(m[0] + (a - m[0]) * f, y, m[1] + (b - m[1]) * f) for a, b in k][::-1]
    t.loft([ring(-W / 2, .95), ring(-W / 2 + .05), ring(W / 2 - .05), ring(W / 2, .95)], LACK, rr=[.8, .5, .5, .8], glatt=False)
    for y in (-W / 2 + .04, 0, W / 2 - .04): t.box((D, y, (H - .22 + s0) / 2), (.07, .07, H - s0 - .25), STAHL, .01, .02)
    for j in (-.5, .5): t.an((D, j * W / 2, s0 + (H - s0) * .5), 0); t.fenster(W / 2 - .2, H - s0 - .75, sprosse=r.randint(0, 1), gitter=r.random() < .3); t.ab()
    for sg in (1, -1):
        t.an((D * .5, sg * (W / 2 - .01), H * .55), 90 * sg)
        if r.random() < .5: t.fenster(.6, .6, dach=True)
        else: t.klima()
        t.ab()
    t.an((D + .03, 0, H - .3), 0); t.schild(min(1.4, W * .5), .24); t.ab(); t.box((D * .45, 0, H + .05), (D * .7, W * .8, .1), BLECH, .02, .05); t.box((D * .3, W * .2, H + .2), (.5, .5, .3), BLECH, .02, .04)
    t.zyl((.12, -W / 2 + .2, -1.6), (.12, -W / 2 + .2, .1), .05, ROST, 8); t.wurm((.1, W / 2 - .2, 0), (.06, W / 2 - .6, -1.8), .025, .2)
    for y in (-W / 2 + .25, W / 2 - .25): t.box((D * .2, y, -.05), (D * 1.2, .1, .12), ROST, .01, .03); t.rohr([(-.5, y, -1.3), (D * .62, y, -.08)], .035, ROST, 8); t.box((.02, y, -.95), (.04, .22, .3), STAHL, .006, .02)
    return t


# ------------------------------------------------ Verbindungen
def geruest(seed, w=3.4, d=2.0, h=2.0):
    t = T(seed); a, b = w / 2 - .06, d / 2 - .06
    for x in (-a, a):
        for y in (-b, b): t.zyl((x, y, 0), (x, y, h), .035, ROST, 8); t.box((x, y, .015), (.2, .2, .03), STAHL, .004, .02)
    for z in (h * .5, h - .05):
        for s in (-1, 1): t.zyl((-w / 2, s * b, z), (w / 2, s * b, z), .026, STAHL, 7); t.zyl((s * a, -d / 2, z), (s * a, d / 2, z), .026, STAHL, 7)
    for s in (-1, 1): t.zyl((-a, s * (b + .04), .05), (a, s * (b + .04), h - .08), .02, ROST, 6); t.zyl((s * (a + .04), -s * b, .05), (s * (a + .04), s * b, h - .08), .02, ROST, 6)
    return t


def konsole(seed, a=2.0):
    t = T(seed)
    for y in (-.75, .75): ipe(t, (-.9, y, -.09), (a, y, -.09)); ipe(t, (-.2, y, -1.45), (a * .82, y, -.2), .12, .08); t.box((.02, y, -.12), (.05, .26, .36), STAHL, .006, .03); t.box((.02, y, -1.35), (.05, .26, .36), STAHL, .006, .03)
    for x in (.35, a * .9): ipe(t, (x, -.95, -.02), (x, .95, -.02), .08, .06, STAHL)
    return t


def kragarm(seed):
    """zwei Träger: 2,2 m auf dem Dach (-x) mit Ballast, 2 m frei (+x); Ursprung Dachkante"""
    t = T(seed)
    for y in (-.75, .75): ipe(t, (-2.2, y, .08), (2.0, y, .08), .2, .11); t.box((-1.9, y, .28), (.5, .34, .22), BLECH, .02, .04); t.rohr([(-.3, y, -1.7), (1.5, y, -.02)], .04, ROST, 8); t.box((.02, y, -1.4), (.05, .24, .34), STAHL, .006, .02)
    for x in (.3, 1.85): ipe(t, (x, -.95, .12), (x, .95, .12), .1, .07, STAHL)
    return t


def rost_(t, x0, x1, y0, y1):
    for y in (y0 + .02, y1 - .02): t.box(((x0 + x1) / 2, y, -.05), (x1 - x0, .04, .14), STAHL, .006, .02)
    for k in range(int((x1 - x0) / .07)): t.box((x0 + .035 + k * .07, (y0 + y1) / 2, -.012), (.008, y1 - y0 - .06, .024), ROST if t.r.random() < .12 else STAHL, .001, .002)
    for y in np.arange(y0 + .15, y1 - .05, .16): t.box(((x0 + x1) / 2, y, -.012), (x1 - x0, .008, .02), STAHL, .001, .002)


def gelaender(t, x0, x1, y, h=.95):
    n = max(1, round((x1 - x0) / 1.0))
    for k in range(n + 1): x = x0 + .03 + k * (x1 - x0 - .06) / n; t.zyl((x, y, -.08), (x, y, h), .018, STAHL, 6)
    t.zyl((x0, y, h), (x1, y, h), .02, ROST, 7); t.zyl((x0, y, h * .55), (x1, y, h * .55), .014, STAHL, 6)


def steg(seed, gel=True, l=2.0, b=.9):
    """Laufsteg längs x, Geländer auf +y, Streben zur Wand auf -y"""
    t = T(seed); rost_(t, -l / 2, l / 2, -b / 2, b / 2)
    if gel: gelaender(t, -l / 2, l / 2, b / 2 - .03)
    for x in (-l / 2 + .2, l / 2 - .2): t.rohr([(x, -b / 2 - .02, -.75), (x, b / 2 - .12, -.1)], .022, ROST, 6); t.box((x, 0, -.11), (.05, b, .06), ROST, .006, .02)
    return t


def bruecke(seed, l=4.0, b=1.05):
    t = T(seed); rost_(t, -l / 2, l / 2, -b / 2, b / 2); n = 4
    for y in (-b / 2, b / 2):
        for z in (-.12, 1.05): t.zyl((-l / 2, y, z), (l / 2, y, z), .035, ROST, 8)
        for k in range(n): x0, x1 = -l / 2 + k * l / n, -l / 2 + (k + 1) * l / n; t.zyl((x0, y, -.12), (x0, y, 1.05), .022, STAHL, 6); t.zyl((x0, y, -.12 if k % 2 else 1.05), (x1, y, 1.05 if k % 2 else -.12), .018, ROST, 6)
    t.wurm((-l / 2, b / 2 + .05, -.1), (l / 2, b / 2 + .05, -.1), .025, .12); t.wurm((-l / 2, -b / 2 - .05, -.1), (l / 2, -b / 2 - .05, -.1), .035, .06, BLECH)
    plane_gitter(t, [[(-.8 + 1.5 * k / 8, b / 2 + .05 + .03 * sin(k * 1.3) * (1 - j / 3), .1 + .3 * j) for j in range(4)] for k in range(9)], .4, .6); return t


def treppe(seed, h=2.0, l=2.1, b=.75):
    t = T(seed); n = 9
    for y in (-b / 2, b / 2):
        ipe(t, (-l / 2, y, -.05), (l / 2, y, h - .05), .16, .06); t.zyl((-l / 2, y, .9), (l / 2, y, h + .9), .018, ROST, 6)
        for k in range(3): t.zyl((-l / 2 + k * l / 2, y, k * h / 2), (-l / 2 + k * l / 2, y, k * h / 2 + .9), .016, STAHL, 6)
    for k in range(n): t.box((-l / 2 + (k + .5) * l / n, 0, (k + .75) * h / n), (.24, b - .04, .03), STAHL, .004, .02)
    return t


def leiter(seed, h=2.0):
    t = T(seed)
    for y in (-.22, .22): t.zyl((.12, y, 0), (.12, y, h), .02, ROST, 7)
    for k in range(7): t.zyl((.12, -.22, .143 + k * .2857), (.12, .22, .143 + k * .2857), .013, STAHL, 6)
    for z in (.4, h - .4): t.box((.04, 0, z), (.16, .5, .04), STAHL, .005, .01)
    return t


def pfosten(seed):
    """Stahlpfosten, 1 m hoch, im Level auf Höhe skaliert"""
    t = T(seed); t.box((0, 0, .5), (.1, .1, 1), ROST, .01, .02); t.box((0, 0, .01), (.26, .26, .02), STAHL, .004, .02); t.box((0, 0, .99), (.22, .22, .02), STAHL, .004, .02); return t


def rohre(seed, l=2.0):
    t = T(seed)
    for y, r_, m in ((-.2, .055, ROST), (-.04, .03, STAHL), (.07, .04, BLECH), (.2, .03, ROST)): t.zyl((.09, y, 0), (.09, y, l), r_, m, 9, zu=False)
    for z in (.3, l - .3): t.box((.05, 0, z), (.1, .56, .04), STAHL, .005, .01)
    t.zyl((.09, -.2, l * .5), (.09, -.2, l * .5 + .06), .085, STAHL, 10); t.rohr(t.bogen((.14, .3, 0), (.2, .33, l / 2), (.14, .3, l), 5), .014, GUMMI, 5, False); return t


def kanal(seed, l=2.0):
    """liegendes Lüftungsrohr mit Beileitungen, längs x"""
    t = T(seed); t.zyl((-l / 2, 0, .32), (l / 2, 0, .32), .17, BLECH, 16)
    for x in (-l / 2 + .03, 0, l / 2 - .03): t.zyl((x - .02, 0, .32), (x + .02, 0, .32), .19, STAHL, 16)
    for x in (-l / 4, l / 4): t.box((x, 0, .08), (.05, .36, .16), ROST, .006, .02)
    t.zyl((-l / 2, .3, .06), (l / 2, .3, .06), .045, ROST, 8, zu=False); t.zyl((-l / 2, -.28, .05), (l / 2, -.28, .05), .03, GUMMI, 7, zu=False); return t


def bogenrohr(seed):
    t = T(seed); t.rohr([(-.6, 0, .32)] + t.bogen((-.25, 0, .32), (.25, 0, .32), (.25, 0, .8), 7) + [(.25, 0, 1.2)], .17, BLECH, 16); t.zyl((.25, 0, 1.2), (.25, 0, 1.25), .26, STAHL, 16); t.box((-.3, 0, .08), (.05, .36, .16), ROST, .006, .02); return t


def kabel(seed):
    """Einheitskabel: x 0..1, Durchhang 1 in z; im Level auf Länge und Durchhang skaliert"""
    t = T(seed)
    for y, f, d in ((-.07, 1, .010), (0, .86, .015), (.08, 1.12, .008), (.03, .72, .007)): t.rohr([(x, y * (1 - .5 * abs(2 * x - 1)), -4 * f * x * (1 - x)) for x in np.linspace(0, 1, 15)], d, GUMMI, 5, False)
    return t


def kabelwand(seed, l=2.0):
    t = T(seed); r = t.r
    for k in range(7): y = -.2 + k * .06; x = .03 + .02 * r.random(); t.rohr([(x, y + .05 * sin(z * 2.1 + k) * (0 < z < l), z) for z in np.linspace(0, l, 7)], r.uniform(.009, .02), GUMMI, 5, False)
    t.wurm((.05, .1, l * .7), (.05, .35, l * .55), .015, .35); t.box((.06, -.02, l * .35), (.1, .34, .42), LACK, .012, .03); t.an((.115, -.02, l * .35), 0); t.schild(.22, .08); t.ab(); return t


# ------------------------------------------------ Kleinteile
def wassertank(seed):
    t = T(seed); n = 18; R = lambda r, z: [(r * cos(2 * pi * k / n), r * sin(2 * pi * k / n), z) for k in range(n)]
    for x in (-.45, .45):
        for y in (-.45, .45): t.box((x, y, .3), (.08, .08, .6), ROST, .008, .02)
    t.box((0, 0, .6), (1.1, 1.1, .06), HOLZ, .008, .03); t.loft([R(.56, .63), R(.58, .7), R(.58, 1.0), R(.6, 1.02), R(.6, 1.08), R(.58, 1.1), R(.58, 1.5), R(.5, 1.66), R(.2, 1.76)], LACK, rr=[.5, .5, 0, .8, .8, 0, 0, .5, .3])
    t.zyl((0, 0, 1.74), (0, 0, 1.82), .18, STAHL); t.rohr([(.55, 0, .75), (.8, 0, .75), (.8, 0, .0)], .03, ROST, 7); return t


def antenne(seed):
    t = T(seed); t.zyl((0, 0, 0), (0, 0, 3.6), .025, STAHL, 7)
    for z, l in ((3.4, .5), (3.2, .6), (3.0, .7), (2.8, .85)): t.zyl((.02, -l / 2, z), (.02, l / 2, z), .008, STAHL, 5)
    t.zyl((-.5, 0, 2.35), (.6, 0, 2.35), .012, STAHL, 5)
    for k in range(7): t.zyl((-.45 + .16 * k, -.25 + .02 * k, 2.35), (-.45 + .16 * k, .25 - .02 * k, 2.35), .006, STAHL, 5)
    for a in (0, 2.1, 4.2): t.rohr([(0, 0, 2.2), (1.0 * cos(a), 1.0 * sin(a), 0)], .005, GUMMI, 4)
    t.wurm((.03, 0, 2.3), (.3, .2, 0), .01, .1); t.box((0, 0, .04), (.4, .4, .08), ROST, .01, .03); return t


def schuessel(seed):
    t = T(seed); t.zyl((0, 0, 0), (0, 0, .7), .03, STAHL, 7); t.box((0, 0, .03), (.4, .4, .06), ROST, .01, .03); t.dreh(pitch=-35, ort=(.05, 0, .85)); n = 20
    v = [[(.55 * r * r, r * cos(2 * pi * k / n), r * sin(2 * pi * k / n)) for k in range(n)] for r in (.05, .2, .35, .5)]; h = [[(p[0] - .015, p[1], p[2]) for p in q] for q in v]
    t.loft(v[::-1], BLECH, (False, False), g=lambda p: .4); t.loft([q[::-1] for q in h[::-1]], BLECH, (False, False), g=lambda p: .6); t.loft([q[::-1] for q in v[::-1]], BLECH, (False, False), g=lambda p: .4); t.loft(h[::-1], BLECH, (False, False), g=lambda p: .6)
    t.zyl((.0, 0, -.45), (.5, 0, 0), .01, STAHL, 5); t.box((.52, 0, 0), (.1, .06, .06), BLECH, .008, .01); t.ab(); return t


def solar(seed):
    t = T(seed); t.dreh(pitch=-28, ort=(0, 0, .55))
    for y in (-.55, .55):
        t.box((0, y, 0), (1.5, 1.02, .035), STAHL, .006, .02)
        for k in range(3):
            for j in range(3): t.box((-.5 + k * .5, y + j * .3 - .3, .02), (.47, .28, .004), GUMMI, .001, .01)
    t.ab()
    for y in (-.9, .9): t.zyl((.55, y, 0), (.55, y, .85), .02, ROST, 6); t.zyl((-.55, y, 0), (-.55, y, .28), .02, ROST, 6)
    return t


def waesche(seed, l=3.0):
    t = T(seed); r = t.r; z = lambda q: 1.95 - .35 * (1 - (2 * q / l) ** 2)
    for x in (-l / 2, l / 2): t.zyl((x, 0, 0), (x, 0, 2.0), .02, ROST, 6)
    t.rohr([(x, 0, z(x)) for x in np.linspace(-l / 2, l / 2, 9)], .005, GUMMI, 4, False); x = -l / 2 + .2
    while x < l / 2 - .5:
        w, h = r.uniform(.3, .75), r.uniform(.5, 1.05); plane_gitter(t, [[(x + w * a / 5 + .02 * b * sin(a), .05 * sin(a * 1.7 + x * 5) * b / 3 + .03 * b, z(x + w * a / 5) - h * b / 3) for b in range(4)] for a in range(6)], .2, .2); x += w + r.uniform(.05, .2)
    return t


def vordach(seed):
    t = T(seed); n = 8; G = [[(2.6 * x / n - 1.3, 2.0 * y / n - 1.0, 2.05 - .35 * y / n - .16 * sin(pi * x / n) * sin(pi * y / n)) for y in range(n + 1)] for x in range(n + 1)]; plane_gitter(t, G)
    for x in (0, n):
        for y in (0, n): p = G[x][y]; t.zyl((p[0], p[1], 0), p, .02, ROST, 6)
    return t


def geruempel(seed):
    t = T(seed); r = t.r; n = 16
    for x, y in ((-.7, .4), (-.05, .55), (.75, -.1)):
        R = lambda f, z: [(x + .29 * f * cos(2 * pi * q / n), y + .29 * f * sin(2 * pi * q / n), z) for q in range(n)]
        t.loft([R(.97, 0), R(1, .02), R(1, .29), R(1.04, .3), R(1, .31), R(1, .58), R(1.04, .59), R(1, .6), R(1, .86), R(.97, .88)], r.choice((LACK, ROST, ROST)), rr=[1, 1, 0, 1, 0, 0, 1, 0, 1, 1])
    for k, (x, y) in enumerate(((-.9, -.3), (-.3, -.25), (.3, .1), (.35, -.55))): t.dreh(yaw=r.uniform(0, 90), ort=(x, y, .18)); t.box((0, 0, 0), (r.uniform(.4, .7), .4, .36), r.choice((HOLZ, BLECH, PLANE)), .01, .03); t.ab()
    for k in range(3): t.rohr([(1.1 + .24 * cos(2 * pi * q / 14), .5 + .24 * sin(2 * pi * q / 14), .09 + k * .17) for q in range(15)], .085, GUMMI, 8, False)
    for k in range(5): t.dreh(yaw=r.uniform(-25, 25), ort=(-.2, -.95 + .06 * k, .02 + .036 * k)); t.box((0, 0, 0), (2.2, .16, .035), HOLZ, .004, .02); t.ab()
    return t


def kasten(seed):
    t = T(seed); t.box((0, 0, .62), (.5, .9, 1.15), LACK, .02, .04); t.box((0, 0, 1.23), (.58, 1.0, .05), BLECH, .01, .03); t.an((.25, 0, .65), 0); t.box((.012, 0, 0), (.02, .8, .95), LACK, .006, .04); t.dreh(ort=(.025, 0, .25)); t.schild(.5, .14); t.ab(); t.ab()
    for k in range(6): t.wurm((.1 - .04 * k, .46, 1.1 - .1 * k), (.3 - .2 * k, 1.1 + .1 * k, .02), .02, .2)
    return t


def lampe(seed):
    t = T(seed); n = 10; t.zyl((0, 0, 0), (0, 0, 2.3), .022, ROST, 6); t.rohr(t.bogen((0, 0, 2.3), (.05, 0, 2.5), (.4, 0, 2.45), 5), .016, ROST, 6); t.rohr([(.4, 0, 2.28), (.4, 0, 2.46)], [.2, .05], BLECH, 12)
    t.loft([[(.4 + .07 * f * cos(2 * pi * k / n), .07 * f * sin(2 * pi * k / n), z) for k in range(n)] for f, z in ((.4, 2.17), (1, 2.22), (1, 2.28))], FENSTER); t.box((0, 0, .03), (.3, .3, .06), ROST, .01, .03); return t


KIT = {"K_Serie_A": lambda: serie(1, False), "K_Serie_B": lambda: serie(7, True), "K_Serie_C": lambda: serie(12, True), "K_Container_A": lambda: container(3, 3.4), "K_Container_B": lambda: container(5, 5.6), "K_Tank": lambda: tank(2), "K_Wagen": lambda: wagen(4),
       "K_Turm": lambda: turm(6), "K_Eigenbau_A": lambda: selbstbau(8, False), "K_Eigenbau_B": lambda: selbstbau(9, True), "E_Erker_A": lambda: erker(10, 2.5, 1.9, 2.4), "E_Erker_B": lambda: erker(11, 3.6, 1.7, 2.3),
       "V_Geruest": lambda: geruest(1), "V_Konsole": lambda: konsole(2), "V_Kragarm": lambda: kragarm(3), "V_Steg": lambda: steg(4), "V_StegOffen": lambda: steg(5, False), "V_Bruecke": lambda: bruecke(6), "V_Treppe": lambda: treppe(7), "V_Leiter": lambda: leiter(8),
       "V_Pfosten": lambda: pfosten(14), "V_Rohre": lambda: rohre(9), "V_Kanal": lambda: kanal(10), "V_Bogen": lambda: bogenrohr(11), "V_Kabel": lambda: kabel(12), "V_KabelWand": lambda: kabelwand(13), "X_Wassertank": lambda: wassertank(1), "X_Antenne": lambda: antenne(2), "X_Schuessel": lambda: schuessel(3),
       "X_Solar": lambda: solar(4), "X_Waesche": lambda: waesche(5), "X_Vordach": lambda: vordach(6), "X_Geruempel": lambda: geruempel(7), "X_Kasten": lambda: kasten(8), "X_Lampe": lambda: lampe(9)}

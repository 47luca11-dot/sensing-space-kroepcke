# Raeder (Achse Y)
def reifen(teil, R, b, felge_r, c, n):
    """geschlossener Reifenquerschnitt; 2. UV-Kanal PROFIL (u = Umfang 0..1, v = quer 0..1) fuer das Laufflaechenprofil"""
    P = []; cr = R - b * .5
    for i in range(34):
        a = math.radians(-128 + 256 * i / 33); P.append((cr + b * .5 * math.cos(a), b * .49 * math.sin(a)))
    P += [(felge_r - .004, b * .30), (felge_r - .004, -b * .30)]
    bm = bmesh.new(); k = len(P); ul = bm.loops.layers.uv.new('PROFIL'); M = TR(c) @ YAX
    V = [[bm.verts.new(M @ Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z))) for r, z in P] for i in range(n)]
    W = [a / 33 for a in range(34)] + [1.1, 1.2]
    for i in range(n):
        for a in range(k):
            j = (i + 1) % n; q = (a + 1) % k; f = bm.faces.new((V[i][a], V[j][a], V[j][q], V[i][q]))
            for lo, u, v in zip(f.loops, (i / n, (i + 1) / n, (i + 1) / n, i / n), (W[a], W[a], W[a] + 1 / 33 if q == 0 else W[q], W[a] + 1 / 33 if q == 0 else W[q])): lo[ul].uv = (u, v)
    return neu('Reifen_' + teil, teil, bm, 'GUMMI')
c = (XV, 0, RV); MY = TR(c) @ YAX
reifen('Rad_v', RV, .062, .100, c, 160)
neu('Felge_V', 'Rad_v', ring([(.092, -.022), (.104, -.024), (.108, -.027), (.112, -.027), (.112, -.022), (.104, -.018), (.100, -.010), (.100, .010), (.104, .018), (.112, .022), (.112, .027), (.108, .027), (.104, .024), (.092, .022), (.089, .012), (.089, -.012)], 120, MY), 'GLANZ')
for i in range(6):
    for d in (-9, 9):
        M = MY @ RZ(i * 60); ys = math.radians(d)
        neu('Speiche_V', 'Rad_v', loft([[M @ Vector((r * math.cos(ys * f), r * math.sin(ys * f) + u, v)) for u, v in rrect(w, t, min(w, t) * .3, 3)] for r, f, w, t in ((.030, .35, .015, .026), (.045, .7, .0105, .022), (.070, 1.0, .0090, .018), (.094, 1.25, .0125, .022))]), 'GLANZ', .001, 2)
neu('Nabe_V', 'Rad_v', rot([(.008, -.032), (.040, -.030), (.043, -.026), (.043, .010), (.040, .016), (.034, .018), (.026, .030), (.008, .032)], 72, MY), 'GLANZ', .0012, 2)
for i in range(5): schraube('Rad_v', MY @ RZ(i * 72) @ TR((.031, 0, -.0305)) @ RX(180), .0035, .002)
M = MY @ RZ(30); neu('Ventil_V', 'Rad_v', rohr([M @ Vector((.092, 0, 0)), M @ Vector((.078, 0, .006)), M @ Vector((.070, 0, .012))], [.0035, .003, .0028], 10, 4), 'GUMMI')
c = (XH, 0, RH); MY = TR(c) @ YAX
reifen('Rad_h', RH, .058, .074, c, 144)
neu('Motor_H', 'Rad_h', rot([(.008, -.034), (.022, -.0335), (.026, -.030), (.060, -.027), (.066, -.024), (.070, -.022), (.082, -.023), (.084, -.021), (.078, -.016), (.0745, -.010), (.0745, .010), (.078, .016), (.084, .021), (.082, .023), (.070, .022), (.066, .024), (.060, .027), (.026, .030), (.022, .0335), (.008, .034)], 120, MY), 'GLANZ', .0006, 2)
for s in (1, -1):
    for i in range(9): schraube('Rad_h', MY @ RZ(i * 40) @ TR((.0545, 0, s * .0268)) @ (Matrix() if s > 0 else RX(180)), .0032, .0018)
    for i in range(18): neu('Rippe', 'Rad_h', kasten(.018, .0022, .0036, MY @ RZ(i * 20 + 10) @ TR((.039, 0, s * .0288))), 'GLANZ', .0006, 1)
neu('Achse_H', 'Rad_h', rot([(.006, -.050), (.006, .050)], 20, MY), 'STAHL')

# Schriftzuege als duenne geschlossene Folien-Geometrie, auf Zylinder gebogen bzw. flach
def schrift(text, h, dicke=.00025, font=r"C:/Windows/Fonts/seguibl.ttf", abst=1.0):
    cu = bpy.data.curves.new('T', 'FONT'); cu.body = text; cu.size = h; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 6; cu.space_character = abst
    if os.path.exists(font): cu.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new('T', cu); sc.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); return bm
def dicker(bm, d):
    r = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces)); vs = [v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)]
    return vs
def folie(text, h, teil, M, R=None, abst=1.0, m='SCHRIFT', d=.00022):
    """M: lokale Ebene x = Leserichtung, y = Schrifthoehe, z = nach aussen. R: um die x-Achse auf Radius biegen (Text laeuft entlang der Achse)"""
    bm = schrift(text, h, abst=abst)
    if R:
        y0, y1 = min(v.co.y for v in bm.verts), max(v.co.y for v in bm.verts); k = y0 + .0025
        while k < y1:
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, k, 0), plane_no=(0, 1, 0)); k += .0025
    vs = set(dicker(bm, d))
    for v in bm.verts:
        z = d if v in vs else -d * 1.5
        if R: a = v.co.y / R; v.co = Vector((v.co.x, (R + z) * math.sin(a), (R + z) * math.cos(a) - R))
        else: v.co.z = z
    neu('Schrift', teil, xf(bm, M), m)
for s in (1, -1):                              # „Bolt“ am Schaft, beidseitig, laeuft die Saeule hinauf
    # lokale Achsen: x = Lenkachse (links hoch, rechts runter lesbar), z = nach aussen (Y*s)
    X = AX * (1 if s > 0 else 1); Z = Vector((0, s, 0)); Y = Z.cross(X)
    c = am(.945) + Z * .0292; M = Matrix(((X.x, Y.x, Z.x, c.x), (X.y, Y.y, Z.y, c.y), (X.z, Y.z, Z.z, c.z), (0, 0, 0, 1)))
    folie('Bọlt', .062, 'Lenker', M, .0292, .98)
    p = am(.945) + X * -.021 + Z * .0292       # Punkt unter dem o (Wortmarke)
    X2 = hax * -1; Y2 = Z.cross(X2); c = H0.lerp(H1, .80) + Z * .0497 + quer * .002
    M = Matrix(((X2.x, Y2.x, Z.x, c.x), (X2.y, Y2.y, Z.y, c.y), (X2.z, Y2.z, Z.z, c.z), (0, 0, 0, 1)))
    folie('417-KRX', .0085, 'Rahmen', M @ TR((0, .012, -.0012)) @ Matrix.Rotation(math.radians(3.25), 4, 'X') if False else M @ TR((0, .012, 0)), None, 1.05)
# Sicherheitsaufkleber auf der Akkuklappe (Fahrerseite)
pk = lambda t: H0.lerp(H1, t) - quer * (hinten(t) + .0026)
Y = (pk(.2) - pk(.8)).normalized(); X = Vector((0, -1, 0)); Z = X.cross(Y); c = pk(.40)
M = Matrix(((X.x, Y.x, Z.x, c.x), (X.y, Y.y, Z.y, c.y), (X.z, Y.z, Z.z, c.z), (0, 0, 0, 1)))
for i, (t, h) in enumerate((('NUR 1 PERSON', .0070), ('AB 18 JAHREN', .0058), ('0,0 PROMILLE', .0058), ('MAX. 100 kg', .0058), ('20 km/h', .0105))):
    folie(t, h, 'Rahmen', M @ TR((0, .030 - .0135 * i - (.003 if i == 4 else 0), 0)))

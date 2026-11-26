# AR-Headset: Bauplan für den Live-Blender (Materialien vorher anlegen: AR_* siehe README). Aufruf: exec(open(p).read()); build()

import bpy, bmesh, math
from mathutils import Vector
coll = bpy.data.collections['AR_Brille']
MAT = {k: bpy.data.materials[n] for k,n in dict(gehaeuse='AR_Gehaeuse_Schwarz', ring='AR_Ring_Grau', polster='AR_Polster', akku='AR_Akku_Grau', visier='AR_Visier_Glas', innen='AR_Innenlinse', sensor='AR_Sensor', akzent='AR_Akzent_Metall').items()}
def sgnpow(v, e): return math.copysign(abs(v)**e, v)
def superell(a, b, cy, n):
    def f(t):
        s, c = math.sin(t), math.cos(t)
        x = a*sgnpow(s, 2/n); y = cy - b*sgnpow(c, 2/n)
        gx = n*abs(x/a)**(n-1)*math.copysign(1,x)/a if x else 0.0
        gy = n*abs((y-cy)/b)**(n-1)*math.copysign(1,y-cy)/b if (y-cy) else 0.0
        N = Vector((gx, gy, 0)); N = N.normalized() if N.length > 1e-9 else Vector((0,-1,0))
        return Vector((x, y, 0)), N
    return f
def rrect(u0,u1,v0,v1,r,steps=3):
    pts=[]
    for cu,cv,a0 in [(u1-r,v1-r,0),(u0+r,v1-r,90),(u0+r,v0+r,180),(u1-r,v0+r,270)]:
        for i in range(steps+1):
            a=math.radians(a0+90*i/steps); pts.append((cu+r*math.cos(a), cv+r*math.sin(a)))
    return pts
def mkobj(name, bm, mat, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = smooth
    return ob
def sweep(name, curve, zf, ts, prof, closed, mat, smooth=True):
    bm = bmesh.new(); rings=[]
    for t in ts:
        P,N = curve(t); P = P.copy(); P.z = zf(t); U = Vector((0,0,1))
        rings.append([bm.verts.new(P + N*u + U*v) for (u,v) in prof])
    m=len(prof); R=len(rings)
    for i in range(R if closed else R-1):
        a=rings[i]; b=rings[(i+1)%R]
        for j in range(m): bm.faces.new((a[j], a[(j+1)%m], b[(j+1)%m], b[j]))
    if not closed:
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    return mkobj(name, bm, mat, smooth)
def lin(a,b,n): return [a+(b-a)*i/(n) for i in range(n+1)]
def circ(n): return [2*math.pi*i/n for i in range(n)]
A,B,NN = 0.082, 0.097, 2.35
CY = 0.012 + B
ring = superell(A, B, CY, NN)
zf_ring = lambda t: 0.022 + (0.050-0.022)*(1+math.cos(t))/2
def cyl(name, c, axis, r, h, mat, seg=24, bevel=0.0008):
    bm=bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    ax=Vector(axis).normalized(); q=Vector((0,0,1)).rotation_difference(ax)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0,0,0), matrix=q.to_matrix())
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(c))
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces)==2 and abs(e.calc_face_angle(0))>0.8], offset=bevel, segments=2, affect='EDGES')
    return mkobj(name, bm, mat)


def build():
    for o in list(coll.objects): bpy.data.objects.remove(o, do_unlink=True)
    global ring, zf_ring, CY
    YF, YB, A, NN = -0.028, 0.185, 0.080, 2.3
    B = (YB-YF)/2; CY = YF + B
    ring = superell(A, B, CY, NN)
    zf_ring = lambda t: 0.024 + (0.052-0.024)*(1+math.cos(t))/2
    sweep('Band_Ring', ring, zf_ring, circ(180), rrect(0.0,0.012,-0.016,0.016,0.005,4), True, MAT['ring'])
    sweep('Band_Polster_vorn', ring, zf_ring, lin(math.radians(-66), math.radians(66), 52), rrect(-0.006,0.0005,-0.0135,0.0135,0.003), False, MAT['polster'])
    sweep('Band_Polster_hinten', ring, zf_ring, lin(math.radians(138), math.radians(222), 32), rrect(-0.008,0.0005,-0.014,0.014,0.004), False, MAT['polster'])
    sweep('Band_Akku', ring, zf_ring, lin(math.radians(146), math.radians(214), 30), rrect(0.010,0.034,-0.034,0.019,0.008,4), False, MAT['akku'])
    P,N=ring(math.pi); c=P+N*0.035; c.z=zf_ring(math.pi)-0.006
    cyl('Band_Rad', c, N, 0.016, 0.007, MAT['akzent'], 40, 0.0012)
    # Stirnmodul direkt vor dem Ring
    TH = math.radians(76)
    E2 = superell(0.099, 0.076, -0.041 + 0.076, 2.2)
    prof2 = rpoly([(0.0,-0.019),(0.028,-0.016),(0.020,0.019),(0.0,0.020)], 0.005)
    sweep('Visier_Gehaeuse', E2, lambda t: 0.046 - 0.006*(t/TH)**2, lin(-TH, TH, 80), prof2, False, MAT['gehaeuse'])
    E3 = superell(0.104, 0.076, -0.050 + 0.076, 2.15)
    shell('Visier_Glas', E3, math.radians(74), 0.034, -0.041, 0.021, 0.012, 80, 18, MAT['visier'], 0.0022)
    E4 = superell(0.079, 0.056, -0.037 + 0.056, 2.0)
    shell('Visier_Innenlinse', E4, math.radians(56), 0.027, -0.021, 0.014, 0.005, 48, 10, MAT['innen'], 0.0015)
    # Gelenke: Gehäuse-Ende -> nächster Ringpunkt dahinter
    for sgn,nm in [(1,'R'),(-1,'L')]:
        Pa,_=E2(sgn*TH*0.93); Pa=Pa.copy()
        best=None
        for d in range(20,100):
            Pr,Nr=ring(sgn*math.radians(d)); q=Pr+Nr*0.006
            if q.y>Pa.y+0.012 and (best is None or (q-Pa).length<(best-Pa).length): best=q
        Pb=best; d=(Pb-Pa); L=d.length; d.normalize(); n=Vector((d.y,-d.x,0))
        if n.x*sgn<0: n=-n
        line=lambda t,Pa=Pa,d=d,L=L,n=n: (Pa + d*(L*t), n)
        sweep('Gelenk_'+nm, line, lambda t: 0.045, lin(0.0,1.0,8), rrect(-0.006,0.006,-0.013,0.013,0.004), False, MAT['gehaeuse'])
        print('Gelenk', nm, tuple(round(v,3) for v in Pa), tuple(round(v,3) for v in Pb))
    for i,(deg,z,r) in enumerate([(-58,0.046,0.0042),(-34,0.049,0.0040),(0,0.050,0.0052),(34,0.049,0.0040),(58,0.046,0.0042)]):
        t=math.radians(deg); P,N=E2(t); c=P+N*0.0235; c.z=z
        cyl('Sensor_%d'%i, c, N, r, 0.003, MAT['sensor'], 20, 0.0005)
        cyl('Sensor_Ring_%d'%i, c - N*0.0004, N, r+0.0012, 0.0024, MAT['akzent'], 24, 0.0004)
def rpoly(pts, r, steps=3):
    out=[]; n=len(pts)
    for i in range(n):
        p0=Vector(pts[i-1]); p1=Vector(pts[i]); p2=Vector(pts[(i+1)%n])
        a=(p0-p1).normalized(); b=(p2-p1).normalized(); A_=p1+a*r; B_=p1+b*r
        for k in range(steps+1):
            t=k/steps; q=(1-t)**2*A_+2*(1-t)*t*p1+t*t*B_; out.append((q.x,q.y))
    return out
def shell(name, E, t0, ztop, zbot, notch, tilt, cols, rows, mat, thick):
    bm=bmesh.new(); grid=[]
    for i in range(cols+1):
        t=-t0+2*t0*i/cols; P,N=E(t); col=[]
        zb = zbot + notch*math.exp(-(t/0.28)**2) + 0.014*(t/t0)**2
        zt = ztop - 0.006*(t/t0)**2
        for j in range(rows+1):
            v=j/rows; z=zt-(zt-zb)*v
            p=P + N*(-tilt*v*v); p.z=z
            col.append(bm.verts.new(p))
        grid.append(col)
    for i in range(cols):
        for j in range(rows): bm.faces.new((grid[i][j],grid[i+1][j],grid[i+1][j+1],grid[i][j+1]))
    ob=mkobj(name, bm, mat)
    s=ob.modifiers.new('Dicke','SOLIDIFY'); s.thickness=thick; s.offset=1.0; s.use_even_offset=True
    return ob

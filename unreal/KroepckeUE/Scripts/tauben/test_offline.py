# Trockentest von spiel/tauben.py ohne Unreal (Attrappe): Figur/Roller fährt durch einen Schwarm.
# python tauben/test_offline.py  -> je Tempo: wann/wie weit vorher fliegt die erste auf, kleinster Abstand Taube–Figur (3D)
import sys, types, math, random, os
class V:
    def __init__(s, x=0., y=0., z=0.): s.x, s.y, s.z = x, y, z
    def __add__(s, o): return V(s.x+o.x, s.y+o.y, s.z+o.z)
    def __mul__(s, k): return V(s.x*k, s.y*k, s.z*k)
class Egal:
    def __getattr__(s, n): return Egal()
    def __call__(s, *a, **k): return Egal()
u = types.ModuleType("unreal"); u.Vector = V; u.Rotator = lambda *a: None
u.Paths = types.SimpleNamespace(project_dir=lambda: "", convert_relative_path_to_full=lambda p: p)
for n in ("GameplayStatics", "SystemLibrary", "TraceTypeQuery", "DrawDebugTrace", "MathLibrary", "EditorAssetLibrary"): setattr(u, n, Egal())
sys.modules["unreal"] = u
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "spiel")); import tauben as TB
TB.strahl = lambda a, b: None; TB.boden_unter = lambda x, y, z: z
class KK: V = {("taube", c): object() for c in TB.CLIPS}; log = staticmethod(print)
TB.K = KK
class C:
    p = 0.
    def play_animation(s, *a): s.p = 0.
    def set_position(s, p, b): s.p = p
    def set_play_rate(s, r): pass
    def get_position(s): return s.p
class A:
    def set_actor_location_and_rotation(s, *a): pass
def lauf(v, roller, n=20, seed=1, vel_null=False):
    random.seed(seed); T = TB.T; T.clear(); T.update(t=0., gruppen={}, voegel=[], naechst_gurr=9e9, spur_i=0, toene=[])
    nx = 41; ra = dict(st=60, nx=nx, x0=-1200, y0=-1200, h=[0.]*nx*nx, ok=[1]*nx*nx)
    g = dict(id=0, dat=dict(raster=ra, R=600, boden=0., sitz=[[2500*math.cos(a), 2500*math.sin(a), 900, 0] for a in range(6)], ruhig=[[3500*math.cos(a), 3500*math.sin(a), 0, 0] for a in range(6)]), voegel=[], cx=0, cy=0, alarm=0, rueck=None, aktiv=False)
    for i in range(n):
        x, y = random.gauss(0, 150), random.gauss(0, 150)
        b = dict(a=A(), c=C(), g=g, x=x, y=y, z=0., kurs=0., zu="boden", sub="stehen", tn=random.uniform(.5, 6), clip=None, rate=1., tempo=1., heim=(x, y, 0.), ort="heim", heim_ort="heim", daheim=True, heim_kurs=0, spur_t=0, hoch=0., mut=random.uniform(.7, 1.15))
        g["voegel"].append(b); T["voegel"].append(b)
    T["gruppen"][0] = g
    pos = V(-2200., 0., 90.); geschw = V(0 if vel_null else v*100, 0, 0)
    S = dict(welt=None, pawn=types.SimpleNamespace(get_actor_location=lambda: V(pos.x, pos.y, pos.z), get_velocity=lambda: geschw), roller=dict(aktiv=bool(roller)))
    dt = 1/30; erst = None; mn = 1e9; alle = None; t = 0
    while pos.x < 2200:
        pos.x += v*100*dt; t += dt
        TB._tick(S, dt)
        for b in T["voegel"]:
            b["c"].p += dt
            if b["zu"] != "boden" and erst is None: erst = (t, min(math.hypot(q["x"]-pos.x, q["y"]) for q in T["voegel"]))
            if b["zu"] in ("boden", "warten", "start", "flug"): 
                dz = max(0, b["z"] - 190); mn = min(mn, math.hypot(math.hypot(b["x"]-pos.x, b["y"]-pos.y), dz))
        if alle is None and all(b["zu"] in ("flug", "start") for b in T["voegel"]): alle = t
    weg = sum(b["zu"] != "boden" for b in T["voegel"])
    print("%4.1f m/s roller=%-5s v0=%-5s erste bei %s m, alle nach %s s, kleinster Abstand %.2f m, aufgeflogen %d/%d" % (v, roller, vel_null, erst and round(erst[1]/100, 2), alle and erst and round(alle-erst[0], 2), mn/100, weg, n))
for a in ((1.5, None), (4.5, None), (5.56, True), (5.56, True, 20, 2, True), (5.56, True, 40, 3), (3.0, True)): lauf(*a)

# Prolog ohne Unreal durchspielen (17.12.): echter prolog.tick + saetze.py mit Attrappen. python -X utf8 satz_simulation.py normal|schnell|ohne|leer [Zufallszahl]. Zeigt Zeitplan und fehlende Sätze; "All of them.", "The whole city." und "Not that way." fehlen hier immer.
import sys,types,ast,math,random,json,time,importlib
MODUS=sys.argv[1]; random.seed(int(sys.argv[2]) if len(sys.argv)>2 else 1)
G=r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"
uhr=[1000.0]; time.time=lambda:uhr[0]
class V:
    def __init__(s,x=0,y=0,z=0): s.x,s.y,s.z=float(x),float(y),float(z)
    def length(s): return math.hypot(s.x,s.y,s.z)
class Nix:
    def __getattr__(s,n): return Nix()
    def __call__(s,*a,**k): return Nix()
    def __bool__(s): return False
    def __iter__(s): return iter(())
u=types.ModuleType("unreal"); u.Vector=V; u.__getattr__=lambda n: Nix(); sys.modules["unreal"]=u
pk=types.ModuleType("spiel"); pk.__path__=[G+r"\Scripts\spiel"]; sys.modules["spiel"]=pk
pr=importlib.import_module("spiel.prolog"); ST=importlib.import_module("spiel.story"); SZ=importlib.import_module("spiel.saetze")
PR=pr.PR; pr.ST=ST
class A:
    def __init__(s,x,y,z=0): s.p=V(x,y,z)
    def get_actor_location(s): return V(s.p.x,s.p.y,s.p.z)
    def get_editor_property(s,n): return False
    def set_actor_location(s,o,*a): s.p=V(o.x,o.y,o.z)
    def set_actor_hidden_in_game(s,*a): pass
    def __getattr__(s,n): return Nix()
tast=set(); log=[]
class KK:
    V={"pr_stimmen":{z["id"]:z.get("dauer") for z in json.load(open(G+r"\Import\stimmen\stimmen.json",encoding="utf-8"))["zeilen"] if z.get("dauer")}}
    INV={}; NAMEN=("Luca1","Luca2","Mo","Carlos","Mech"); PROJ="x"; P={"sens":1}
    def gedrueckt(s,k): return k in tast
    def unten(s,k): return k=="O" and PR.get("phase")=="abmelden"
    def modul(s,n): return M.get(n)
    def log(s,*a):
        t=" ".join(map(str,a)); 
        if "Sätze" in t or "Error" in t or "rror" in t: print("   LOG",t)
    def hh(s): return 90.0
    def spur(s,*a): return (False,None,None,None)
K=KK(); pr.K=K; SZ.K=K; SZ.pr=pr; pr.SZ=None if MODUS=="ohne" else SZ
spawn=A(0,0); S=dict(pawn=spawn,cm=Nix(),pc=Nix(),arm=Nix(),mesh=Nix(),yaw=0.0,pitch=0.0,figur="Luca1",welt=1); K.S=S
pas=types.SimpleNamespace(PA={}); sm=types.SimpleNamespace(SM={}); we=types.SimpleNamespace(WE={"zustand":"real"},VIRTUELL_SONNE=None); we.setzen=lambda S,z:we.WE.update(zustand=z)
sc=types.SimpleNamespace(); fl=[0]
def ff(S_,d): fl[0]=uhr[0]+d; S["holo_flacker"]=True; log.append((uhr[0],"*","FLACKERN"))
sc.holo_flackern=ff
M=dict(passanten=pas,smog=sm,welten=we,scan=sc); PR.update(we=we)
ton={}
def stimme(sp,s,kanal="dialog",laut=1.0):
    d=K.V["pr_stimmen"].get(pr.stimme_id(s)); 
    if kanal in ton and ton[kanal][0]>uhr[0]+.15: log.append((uhr[0],"!","ABGEBROCHEN: "+ton[kanal][1]))
    if d: ton[kanal]=(uhr[0]+d,s)
    log.append((uhr[0],sp,s)); return d
def stop(kanal=None):
    for k in [kanal] if kanal else list(ton):
        if k in ton and ton[k][0]>uhr[0]+.15: log.append((uhr[0],"!","ABGEBROCHEN: "+ton[k][1]))
        ton.pop(k,None)
pr.stimme=stimme; pr.stimme_stop=stop; pr.spricht=lambda k="dialog":k in ton and ton[k][0]>uhr[0]
for n in ("setz","balken","werbe_kamera","kolonie_zeigen","kapsel_kamera","kapsel_blick","tv_tick","tv_an","_npc_brillen_tick","_figur_weg","_winde_weg","_winde_bauen","_geraet_bett","_geraet_nehmen","kamera_frei","koerper","_brille_ab","_punkte_figur","_kiosk_kamera","_kiosk_blick","_regie_tick","_datensturm_aufbau","_lichtsaeulen_weg","_lichtsaeule","_dach_kamera","_leiter_tick","_aussteigen_tick","_aussteigen_vorbereiten","_lift_stellen","_ragdoll_tick","zeitlupe","_halt","kapsel_dinge","_fremder_ort"): setattr(pr,n,lambda *a,**k:None)
pr.kapsel_dinge=lambda:{"luke":1,"tv":1,"geraet":1,"fenster":1,"schlauch":1}
pr.kapsel_ziel=lambda d: "geraet" if "geraet" in d else ("tv" if PR.get("k_schritt")=="konto" and PR["phase"]=="kapsel" else "luke")
pr.blende=lambda b,*a:PR.update(blende=b); pr.boden=lambda *a:0.0; pr.k_welt=lambda p:V(-1000,5000,2300); pr.k_richt=lambda p:V(1,0,0)
pr._setze_figur=lambda S_,o,y:setattr(spawn,"p",V(o.x,o.y,o.z)); pr.figur_npc=lambda n,o,y:A(o.x,o.y,o.z); pr._ragdoll=lambda a,f:False
pr.mesh=lambda *a,**k:None; pr.licht=lambda *a,**k:None; pr._fremder_weg_echt=None
PR.update(S=S,t=0,t_ges=0,skip_t=0,blende=1.0,blende_ziel=None,modus="frei",ich="Luca1",ich_name="LUCA 1",carlos="Carlos",haendler="Mech",wackeln=0,kapsel_yaw=0,kp={"luke":(1,0,0)},lift_o=V(-180,4600,2310),glitch_n=6.0,lichtsaeulen=[],kam=None,phase="laden",kapseln={},nachbar=dict(led=A(-900,5040,2310),mid=None),kiosk=V(-4843,1769,100),kiosk_p=dict(kunde_vor_theke=(-5249,1615,100),yaw_kunde_zur_theke=0,haendler_stand=(-5350,1600,100),thekenplatte_uebergabe=(0,0,0)))
pr._lift_stellen=lambda x:PR.update(lift_s=x)
pr._haendler_hin=lambda *a:None; PR["haendler_a"]=A(-5400,1600)
def kf(S_):
    PR["phase"]="kiosk_aus"; PR["t"]=0.0
pr._kiosk_fertig=kf
L=[dict(i=i,x=random.uniform(-2500,2500),y=random.uniform(-2500,2500),w=random.uniform(0,6.28)) for i in range(44)]+[dict(i=44,x=900.,y=600.,w=0,schleife=0)]
if MODUS!="leer": pas.PA.update(L=L)
R=[dict(x=x,y=y,gesagt=False) for x,y in ((-1500,3900),(-2300,3200),(-3200,2600),(-3900,2100),(-4400,1900))]; pas.PA.update(rauch=R,r_nah=False,r_t=4.0,r_i=0)
if MODUS!="ohne": SZ.neu()
dt=1/60; ph=None; tempo=560.0 if MODUS=="schnell" else 300.0; wp=0
def geh(x,y):
    d=math.hypot(x-spawn.p.x,y-spawn.p.y)
    if d>5: spawn.p.x+=(x-spawn.p.x)/d*tempo*dt; spawn.p.y+=(y-spawn.p.y)/d*tempo*dt
    return d
pr.springe(S,"kapsel"); t0=uhr[0]; letzt=0
while PR["phase"]!="ende" and uhr[0]-t0<700:
    uhr[0]+=dt; tast.clear(); p=PR["phase"]; t=PR["t"]
    if S.get("holo_flacker") and uhr[0]>fl[0]: S["holo_flacker"]=False
    if p!=ph: log.append((uhr[0],"=","PHASE "+str(p))); ph=p; wp=0
    dia=PR.get("dialog")
    if uhr[0]-letzt>1.2:
        e=False
        if MODUS=="schnell" and p!="kiosk": e=random.random()<.5
        if p=="kapsel" and dia is None and PR.get("k_schritt") in("konto","frei"): e=True
        if p in("login","wach") and dia is None and t>1: e=True
        if p=="dach" and wp: e=True
        if e: tast.add("E"); letzt=uhr[0]
    if p=="dach" and t>(1 if MODUS=="schnell" else 6): wp=1 if geh(-180,4600)<120 else 0
    if p=="smog" and t>2:
        z=[(-2300,3000),(-4843,1769),(-4950,1744),(-5249,1615)][min(wp,3)]
        if geh(*z)<90 and wp<3: wp+=1
    if p=="smog":
        pas.PA["r_t"]-=dt
        for r in R:
            d=math.hypot(r["x"]-spawn.p.x,r["y"]-spawn.p.y)
            if d<pas.PA.get("r_reich",480) and PR.get("dialog") is None and pas.PA["r_t"]<=0 and not r["gesagt"]:
                r["gesagt"]=True; pas.PA["r_t"]=9.0
                if not pas.PA["r_nah"]: pas.PA["r_nah"]=True; pr.sagen(ST.SMOG_NAH)
                elif pas.PA["r_i"]<2: pr.sagen([("PASSANT",ST.SMOG_MURMELN[pas.PA["r_i"]])]); pas.PA["r_i"]+=1
    if p=="virtuell":
        for q in L: q["x"]+=math.cos(q["w"])*130*dt; q["y"]+=math.sin(q["w"])*130*dt
        L[-1]["schleife"]=int(t/11); L[-1].update(x=900.,y=600.)
    if p=="uhr" and PR.get("uhr_dialog") is None: geh(300,250)
    if p=="wach_dach" and t>2: geh(-900,5040)
    a=PR.get("fremder")
    if a and a["fall"] and not a["weg"]:
        a["weg"]=True; log.append((uhr[0],"*","SPRUNG t=%.1f"%a["t"])); pr.sagen(ST.NACH_STURZ,fertig=lambda:pr.springe(S,"abmelden"))
    pr.tick(S,dt)
for z in log: print("%6.1f %-9s %s"%(z[0]-t0,z[1],z[2])) if MODUS!="kurz" else None
alle=set()
def samm(x):
    if isinstance(x,str): alle.add(ST.t(x,"LUCA 1"))
    elif isinstance(x,dict): [samm(v) for v in x.values()]
    elif isinstance(x,tuple) and len(x)>1 and isinstance(x[0],str): samm(x[1])
    elif isinstance(x,(list,tuple)): [samm(v) for v in x]
for n in ("KAPSEL_START","NACH_WERBUNG","KONTO_GEDANKEN","DACH","LIFT","SMOG","SMOG_NAH","SMOG_MURMELN","SMOG_LUFT","GESTALT","KIOSK","ZURUECK","ANKUNFT","PASSANTEN","SCHLEIFE","WELLE","FLUESTERN","UHR","DURCHSAGE","TUER","NACH_STURZ","WACH","NACHBAR_ROT","HOLO_REAKTION","HOLO_GEDANKEN","KAPSEL_DINGE"): samm(getattr(ST,n))
for x in ST.WERBUNG: samm(x[1])
samm("Not that way. The lift.")
da={z[2] for z in log}; print("ENDE",PR["phase"],"%.0f s"%(uhr[0]-t0),"| Aufnahmen",len(alle),"fehlen:",sorted(x for x in alle if x not in da)); print("abgebrochen:",[z[2][13:] for z in log if z[1]=="!"])

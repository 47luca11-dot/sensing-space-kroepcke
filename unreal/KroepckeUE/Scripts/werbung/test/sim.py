import sys,types,math,random,json,time
sys.path.insert(0,"Scripts")
class V:
    def __init__(s,x=0,y=0,z=0): s.x,s.y,s.z=x,y,z
    def __sub__(a,b): return V(a.x-b.x,a.y-b.y,a.z-b.z)
    def length(s): return math.sqrt(s.x**2+s.y**2+s.z**2)
u=types.ModuleType("unreal"); u.Vector=V
class Rot:
    def get_forward_vector(s): return V(-0.80,-0.55,0.2)
class CM:
    def get_camera_location(s): return V(0,0,170)
    def get_camera_rotation(s): return Rot()
u.GameplayStatics=types.SimpleNamespace(get_player_camera_manager=lambda w,i:CM())
u.SystemLibrary=types.SimpleNamespace(line_trace_single=lambda *a:None)
u.TraceTypeQuery=types.SimpleNamespace(TRACE_TYPE_QUERY1=0); u.DrawDebugTrace=types.SimpleNamespace(NONE=0)
sys.modules["unreal"]=u
import spiel.werbung as w
uhr=[1000.0]; w.time=types.SimpleNamespace(time=lambda:uhr[0])
WE={"zustand":"virtuell"}; blitze=[]
mods=dict(welten=types.SimpleNamespace(WE=WE),scan=types.SimpleNamespace(verschleiss=lambda S:VER[0],getragen=lambda S:False,bild_riss=lambda S,d,s:blitze.append((uhr[0],d,round(s,2)))))
class K: pass
K=K(); K.TEST={}; K.V={"werbung":{}}; K.log=lambda *a:print("LOG",*a); K.modul=lambda n:mods.get(n); K.hat=lambda t:True
VER=[0.12]
class P:
    def get_actor_location(s): return V(0,0,92)
S={"pawn":P(),"welt":None,"ui_ton":[]}; K.S=S; K.PROJ='.'; w.K=K
plan=json.load(open("Import/werbung/werbung_plan.json",encoding="utf-8"))["screens"]
def lauf(sek,zustand,ver):
    WE["zustand"]=zustand; VER[0]=ver; w.W.clear(); blitze.clear()
    w.W.update(T=0.0,bereit=True,ls=True,screens={},code=0,code_seit=-99.0,flacker=0.0,produkt=None,kegel=[],fehler=0,sync_t=0,licht_t=0,versuch=0,riss={},riss_n=6.0,noon_t=-99.0,plan=plan,Z=110.0,inhalt=96.0,tk_dauer=14.0,erste=24.0)
    for sid,m,n in(("hero",(-3900,-3200,1300),(.33,.94,0)),("nord",(-1300,-5000,1100),(.8,.6,0)),("west",(-4500,1400,1100),(1,0,0))):
        w.W["screens"][sid]=dict(mid=types.SimpleNamespace(set_scalar_parameter_value=lambda *a:None),meta=plan[sid],P=dict(typ="flat",mitte=m,n=n,w=10,h=7),mitte=V(*m),mix=0.0,gesetzt={},tiefe=0.0,dim=1.0,licht=None,flaeche=80,farbe=[0,0,0])
    an={k:0.0 for k in w.W["screens"]}
    for i in range(int(sek*60)):
        uhr[0]+=1/60; w.tick(S,1/60)
        for k,s in w.W["screens"].items(): an[k]+=s["sicht"]/60
    i=w.info(); print(zustand,"Verschleiß",ver,"Risse",i["risse"],"Botschaft sichtbar s",{k:round(v,1) for k,v in an.items()},"Bildrisse",len(blitze),"Fehler",w.W["fehler"])
for v in (0.12,1.0): lauf(300,"virtuell",v)
lauf(300,"normal",0.12); lauf(60,"real",0.12)
# Prolog-Glitch: 0,2 s echte Stadt
lauf(3,"virtuell",0.1); WE["zustand"]="real"; S["ui_ton"].clear(); m=[]
for i in range(12): uhr[0]+=1/60; w.tick(S,1/60); m.append(w.W["screens"]["hero"]["sicht"])
WE["zustand"]="virtuell"
for i in range(30): uhr[0]+=1/60; w.tick(S,1/60)
print("Prolog-Glitch",m[0],m[-1],"danach",w.W["screens"]["hero"]["sicht"],"Ton",S["ui_ton"],"code",w.W["code"])

w.start(S); print("mit Schalter: aus =", w.W.get("aus")); w.tick(S,.016)
K.TEST["werbung_an"]=True; w.start(S); print("Start ohne Level (Fehler gefangen): aus =", w.W.get("aus"), "ls", w.W.get("ls"))
lauf(1,"virtuell",.1); del w.W["riss_n"]
for i in range(12): uhr[0]+=1/60; w.tick(S,1/60)
print("nach Dauerfehler: aus =", w.W.get("aus"), w.W.get("tick_fehler"))

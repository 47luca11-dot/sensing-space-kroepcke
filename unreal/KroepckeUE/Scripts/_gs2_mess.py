# fps je Anzeige: 3 s einschwingen, 10 s zählen -> Saved/gs2_mess.txt (eine Zeile je Lauf)
import unreal, time, sys, json
S=sys.modules["spiel.kern"].S; P=sys.modules["spiel.splats"].SP; Z=dict(t=time.time(), n=0)
def _t(dt):
    d=time.time()-Z["t"]
    if d>3: Z["n"]+=1
    if d>13:
        unreal.unregister_slate_post_tick_callback(Z["h"]); p=S["pawn"].get_actor_location(); g=P["gs"].get(S["figur"])
        sp=unreal.SystemLibrary.get_console_variable_float_value
        open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\gs2_mess.txt","a").write(json.dumps(dict(zeit=time.strftime("%H:%M:%S"),figur=S["figur"],splat=bool(P["an"] and g and g["komp"] is not None),fps=round(Z["n"]/10.0,1),pos=[round(p.x),round(p.y)],yaw=S["yaw"],sp=sp("r.ScreenPercentage"),rt=sp("r.Lumen.HardwareRayTracing"),pool=sp("r.Streaming.PoolSize")))+"\n")
Z["h"]=unreal.register_slate_post_tick_callback(_t)

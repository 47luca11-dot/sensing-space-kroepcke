import unreal, time, sys, json
S=sys.modules["spiel.kern"].S; P=sys.modules["spiel.splats"].SP; m=P["gs"]["Luca1"]["mpc"]; Z=dict(t=time.time(), w=[], z=[])
def _t(dt):
    try:
        v=unreal.MaterialLibrary.get_vector_parameter_value(S["welt"],m,"B192"); Z["w"].append((round(time.time()-Z["t"],2),round(v.g,2)))
        s=S["mesh"].get_socket_transform("spine_03",unreal.RelativeTransformSpace.RTS_COMPONENT); Z["z"].append(round(s.translation.z,2))
    except Exception as e: Z["f"]=str(e)[:200]
    if time.time()-Z["t"]>16:
        unreal.unregister_slate_post_tick_callback(Z["h"])
        open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\gs2_blink.txt","w").write(json.dumps(dict(n=len(Z["w"]),blink=[w for w in Z["w"] if w[1]>.02],brust=[min(Z["z"] or [0]),max(Z["z"] or [0])],f=Z.get("f"))))
Z["h"]=unreal.register_slate_post_tick_callback(_t)

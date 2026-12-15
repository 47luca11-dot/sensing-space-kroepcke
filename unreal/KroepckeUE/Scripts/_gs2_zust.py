import sys, json, unreal
S=sys.modules["spiel.kern"].S; P=sys.modules["spiel.splats"].SP
cm=unreal.GameplayStatics.get_player_camera_manager(S["welt"],0).get_camera_location()
open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\gs2_zust.txt","w").write(json.dumps(dict(an=P["an"],kam=[round(cm.x),round(cm.y),round(cm.z)],keys={k:(round(v,2) if isinstance(v,float) else v) for k,v in S.items() if isinstance(v,(int,float,bool,str))}))[:1500])

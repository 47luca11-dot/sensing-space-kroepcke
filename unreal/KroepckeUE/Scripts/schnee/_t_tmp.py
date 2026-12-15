import builtins
builtins._sn_tag = "ds8_e_gegen"
builtins._sn_res = "900x1500"
import unreal, builtins, spiel.kern as K
d = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\SchneeShots"
tag = getattr(builtins, "_sn_tag", "test")
unreal.SystemLibrary.execute_console_command(K.S["welt"], 'HighResShot %s filename="%s/%s.png"' % (getattr(builtins, "_sn_res", "1"), d, tag))
print("shot", tag, "dt", round(K.S.get("_dt", 0), 4))

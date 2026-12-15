import unreal, sys, os
import spiel.kern as K, spiel.splats as P, spiel.holo as H
TAG = open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\HoloShots\tag.txt").read().strip()
w = K.S["welt"]
d = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Saved\HoloShots"
os.makedirs(d, exist_ok=True)
unreal.SystemLibrary.execute_console_command(w, 'HighResShot 1920x1080 filename="%s\%s.png"' % (d, TAG))
print("holo", P.SP.get("ho"), P.SP.get("holo"), "HO ok", H.HO.get("ok"), "gewicht", H.HO.get("gewicht"), "ziel", H.HO.get("ziel") and H.HO["ziel"].get_name(), "panel", bool(H.HO.get("panel")))
print("text", (H.HO.get("text") or "")[:300])

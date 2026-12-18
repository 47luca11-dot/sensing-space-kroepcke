# t.sh datei stoer_uhr.py: erzwingt mitten in Rileys Gespräch einen Flüster-Glitch (Fehler vom 17.12.); danach muss die Szene normal weitergehen
import unreal, spiel.kern as K
pr = K.modul("prolog"); PR = pr.PR; Z = dict(n=0)
def tick(dt):
    d = PR.get("dialog")
    if PR.get("phase") == "uhr" and PR.get("uhr_dialog") and d and d["i"] in (1, 4) and PR.get("t", 0) > 5.2 and Z.get("i") != d["i"]:
        Z["i"] = d["i"]; Z["n"] += 1; pr.SZ._z()["fl"] = ([("STIMME", pr.ST.FLUESTERN[2])], lambda: None); PR["glitch_n"] = 0.0; K.log("Störtest: Glitch im Gespräch", d["i"])
    if PR.get("phase") in ("tuer", "fertig") and Z["n"]: K.log("Störtest bestanden"); unreal.unregister_slate_post_tick_callback(h)
h = unreal.register_slate_post_tick_callback(tick); print("Störtest an")

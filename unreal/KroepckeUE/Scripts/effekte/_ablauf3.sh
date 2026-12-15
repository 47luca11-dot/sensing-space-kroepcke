#!/bin/bash
# Verschleiß: Brille auf, Drohnen-Durchblitzen, Brillen-Glitch, Holo-Flackern. Arg1 = PID, Arg2 = Präfix
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/effekte"
PID=$1; T=${2:-a}
fok() { powershell -NoProfile -ExecutionPolicy Bypass -File fokus.ps1 $PID >/dev/null; sleep 0.5; }
sh() { fok; ./t.sh shot "$1" | head -1; sleep 2.5; }
./t.sh py 'import spiel.kern as K, spiel.scan as SC
K.TEST["verschleiss"] = 0.85
if SC.SC["brille_ziel"] < 0.5: K.TEST["einmal"].add("N")
print("verschleiss", SC.verschleiss(K.S))' | head -1
sleep 5
./t.sh py 'import spiel.kern as K, spiel.scan as SC, spiel.drohnen as Dr
SC.SC["dr_bis"] = SC.SC["uhr"] + 999; SC.DROHNEN["halten"] = 1.0
vis = [(d["i"], round(((d["draw"][0]-K.S["pawn"].get_actor_location().x)**2 + (d["draw"][1]-K.S["pawn"].get_actor_location().y)**2) ** 0.5 / 100)) for d in Dr.D.get("liste", []) if d.get("bereit")]
print("drohnen bereit", len(vis), sorted(vis, key=lambda x: x[1])[:4], "an", Dr.D.get("an"))' | head -1
sleep 2; sh ${T}_6_drohnen_sichtbar
./t.sh py 'import spiel.scan as SC
SC.SC["gl_bis"] = SC.SC["uhr"] + 999; SC.SC["gl_st"] = 0.8; SC.SC["gl_n"] = SC.SC["uhr"] + 9999
print("glitch")' | head -1
sleep 1; sh ${T}_7_brillen_glitch
./t.sh py 'import spiel.scan as SC
SC.SC["gl_bis"] = 0; SC.SC["dr_bis"] = 0; SC.DROHNEN["halten"] = 0.85
SC.holo_flackern(__import__("spiel.kern", fromlist=["x"]).S, 30.0)
print("flackern")' | head -1
sleep 1.5; sh ${T}_8_holo_flackern
./t.sh py 'import spiel.kern as K, spiel.holo as H
H.HO["fl_t"] = None; K.S["holo_flacker"] = False; K.TEST["verschleiss"] = None
print("ende", K.S.get("holo_flacker"))' | head -1
echo FERTIG

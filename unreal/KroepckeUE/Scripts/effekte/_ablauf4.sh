#!/bin/bash
# Bildzeit: normal, Holo3, Holo alt, Enthüllen (Standbild), Brillen-Glitch. Arg1 = PID
cd "/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/unreal/KroepckeUE/Scripts/effekte"
PID=$1
fok() { powershell -NoProfile -ExecutionPolicy Bypass -File fokus.ps1 $PID >/dev/null; sleep 0.5; }
mess() { fok; sleep 2; ./t.sh datei _messen.py | head -1; sleep 12; ./t.sh py 'import builtins
st = builtins._eff_mess
print("MESSUNG '"$1"'", "fertig" if st["fertig"] else "LAEUFT", "Bilder", st["n"], "mittel %.1f ms" % (1000 * st["s"] / max(1, st["n"])), "max %.1f ms" % (1000 * st["mx"]))' | head -1; }
mess normal
./t.sh taste "ö"; sleep 3; mess holo3
./t.sh py 'import unreal, spiel.kern as K, spiel.holo as H
K.V["_neu"] = (K.V["m_pp_holo"], K.V["mpc_holo"]); K.V["m_pp_holo"] = unreal.load_asset("/Game/Spiel/Holo/M_PP_Holo"); K.V["mpc_holo"] = unreal.load_asset("/Game/Spiel/Holo/MPC_Holo"); K.V["holo3"] = False; H.HO["gewicht"] = None; H._hb_leeren
print("alt")' | head -1
sleep 2; mess holo_alt
./t.sh py 'import spiel.kern as K, spiel.holo as H
K.V["m_pp_holo"], K.V["mpc_holo"] = K.V["_neu"]; K.V["holo3"] = True; H.HO["gewicht"] = None
print("neu")' | head -1
./t.sh taste "ö"; sleep 3
./t.sh py 'import spiel.scan as SC
SC.SC["enth_fest"] = 1.2
print("fest")' | head -1
./t.sh taste "N"; sleep 2; mess enthuellen
./t.sh py 'import spiel.scan as SC
SC.SC["enth_fest"] = None
print("los")' | head -1
sleep 4
./t.sh py 'import spiel.scan as SC
SC.SC["gl_bis"] = SC.SC["uhr"] + 999; SC.SC["gl_st"] = 0.8; SC.SC["gl_n"] = SC.SC["uhr"] + 9999
print("glitch")' | head -1
sleep 1; mess brillen_glitch
./t.sh py 'import spiel.scan as SC
SC.SC["gl_bis"] = 0; SC.SC["gl_n"] = SC.SC["uhr"] + 20
print("glitch aus")' | head -1
mess brille_auf
./t.sh taste "N"; sleep 2
echo FERTIG

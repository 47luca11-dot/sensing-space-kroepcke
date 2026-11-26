#!/usr/bin/env bash
# Komplette Andis-Kette wie LUCA 1: bau_kette.sh <person.ply> <ausgabeordner>
set -e
S="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover/.claude/skills/figur-einbauen/scripts"
P="/c/Users/luca/Documents/Sensing Space/Claude Code/pipeline/scans/andis_lidar_20261123/08_figur"
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
PY="/c/.venv/Scripts/python.exe"
SRC="$1"; F="$2"; mkdir -p "$F"
SAVE="import bpy; bpy.ops.wm.save_mainfile()"
echo "1 figur_finger"; "$BL" -b --factory-startup --python "$S/figur_finger.py" -- --id andis --quelle "$SRC" --out "$F" --voxel 0.004 --schliessen 2 --carlos "$P/vorlage_person1.glb" --skelett_von bv9 > "$F/_log_bau.txt" 2>&1
grep REPORT "$F/_log_bau.txt" | cut -c1-400
SCAN=$(grep REPORT "$F/_log_bau.txt" | "$PY" -I -c "import sys,json; r=json.loads(sys.stdin.read().split('REPORT ',1)[1]); print(r['splats']['teile'][0])")
echo "   Scan-Splats: $SCAN"
echo "2 haende_proportion"; "$BL" -b "$F/andis.blend" --python "$S/haende_proportion.py" --python-expr "$SAVE" -- --id andis --out "$F" > "$F/_log_haende.txt" 2>&1
echo "3 gang"; "$BL" -b "$F/andis.blend" --python "$S/gang.py" --python-expr "$SAVE" -- --id andis --out "$F" > "$F/_log_gang.txt" 2>&1; grep REPORT "$F/_log_gang.txt" | cut -c1-300
echo "4 arm_nachtrennen"; "$BL" -b "$F/andis.blend" --python "$S/arm_nachtrennen.py" --python-expr "$SAVE" -- --id andis --out "$F" --mesh > "$F/_log_trennen.txt" 2>&1; grep REPORT "$F/_log_trennen.txt" | cut -c1-300
echo "5 Löcher"; "$BL" -b --factory-startup "$F/andis.blend" --python "$P/loecher_schliessen.py" --python-expr "$SAVE" -- --id andis --out "$F" 2>&1 | grep REPORT
echo "6 Mesh bereinigen"; "$BL" -b --factory-startup "$F/andis.blend" --python "$P/mesh_bereinigen.py" --python-expr "$SAVE" -- --id andis --out "$F" 2>&1 | grep REPORT | cut -c1-200
echo "7 Füll-Splats weg"; "$PY" -I -c "
import sys,json,numpy as np; sys.path.insert(0,sys.argv[1]); import splat_werkzeug as SW
N=int(sys.argv[3]); d=sys.argv[2]
p,a=SW.lesen(d+'/andis_splats.ply'); SW.schreiben(d+'/andis_splats_mit_fuellsplats.ply',p,a); SW.schreiben(d+'/andis_splats.ply',p,a[:N])
raw=np.fromfile(d+'/andis_skin.bin',np.uint8).reshape(-1,8); raw.tofile(d+'/andis_skin_mit_fuellsplats.bin'); raw[:N].tofile(d+'/andis_skin.bin')
j=json.load(open(d+'/andis_skin.json')); j['count']=N; j['parts']=[N]; j['luecken_gefuellt']=0; j['fuellsplats_entfernt']='eingebackene Glanz-Flecken; dunkles Fuell-Mesh deckt duenne Stellen'
json.dump(j,open(d+'/andis_skin.json','w'),ensure_ascii=False); print('   von',len(a),'auf',N)" "$S" "$F" "$SCAN"
echo "8 nachbessern"; cp "$F/andis_splats.ply" "$F/andis_splats_vor_nachbessern.ply"
"$PY" -I "$S/figur_nachbessern.py" "$F/andis_splats_vor_nachbessern.ply" "$F/andis_splats_nachgebessert.ply" --skin "$F/andis_skin.bin" --joints "$F/andis_skin.json" --nur kleidung,kopf,rueckseite | grep REPORT
echo "9 Glanz dämpfen"; "$PY" -I "$P/glanz_daempfen.py" "$F/andis_splats_nachgebessert.ply" "$F/andis_splats.ply" "$F/andis_skin.bin" "$F/andis_skin.json" "$S" 0.65 24
H="/c/Users/luca/Documents/Sensing Space/Claude Code/output/hannover"
echo "10 Hände anpassen (Form: figuro LUCA 2)"; "$BL" -b "$F/andis.blend" --python "$P/haende_anpassen.py" --python-expr "$SAVE" -- --id andis --stl "$H/figuren/bv10/figuro_bv10.stl" --out "$F" --scripts "$S" --handlaenge 0.189 > "$F/_log_handanpassung.txt" 2>&1; grep HANDANPASSUNG "$F/_log_handanpassung.txt" | cut -c1-300
echo "11 Hände einsetzen"; "$BL" -b "$F/andis.blend" --python "$S/haende_einsetzen.py" --python-expr "$SAVE" -- --id andis --out "$F" > "$F/_log_haende_einsetzen.txt" 2>&1; grep REPORT "$F/_log_haende_einsetzen.txt" | cut -c1-300
echo "12 Mesh bereinigen"; "$BL" -b --factory-startup "$F/andis.blend" --python "$P/mesh_bereinigen.py" --python-expr "$SAVE" -- --id andis --out "$F" 2>&1 | grep REPORT | cut -c1-300
echo FERTIG

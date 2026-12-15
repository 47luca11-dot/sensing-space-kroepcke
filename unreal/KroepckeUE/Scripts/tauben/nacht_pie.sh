#!/bin/bash
# PIE-Prüfung der Tauben unter der Editor-Sperre (erst starten, wenn Play/UI Bescheid gibt)
cd "$(dirname "$0")/.."; . ./_speicher.sh
N=tauben; SH=../Saved/Kroepcke_Shots; L=../Import/Tauben/nacht_pie.txt; : > $L
ue() { timeout ${2:-150} uv run --no-project --python 3.11 python tauben/ue_beharrlich.py "$1" 2 2>&1 | grep -v "^$\|Deprecat" | tail -${3:-4} | cut -c1-400; }
mit() { { echo "_TB = ($2)"; cat tauben/$1; } > tauben/_np_tmp.py; ue tauben/_np_tmp.py; }
warte() { for i in $(seq 1 ${2:-60}); do [ -f "$1" ] && return 0; sleep 4; done; echo "ZEIT $1"; return 1; }
bash _lock.sh nimm editor $N 10 ${1:-16} >> $L || { cat $L; exit 1; }
T0=$(date +%s); zeit() { [ $(( $(date +%s) - T0 )) -lt ${1} ]; }
G=$(ue_gb); P=$(ue _pie_frei.py 150 3 | grep -o "PIE_[A-Z]*" | head -1)
if [ "$P" != PIE_FREI -a "$P" != PIE_HALT ] || [ "${G:-99}" -gt 26 ]; then echo "nicht bereit: $P ${G}GB" >> $L; bash _lock.sh frei editor $N; cat $L; exit 1; fi
echo "== PIE $(date +%H:%M:%S) ${G}GB" >> $L
rm -rf $SH/tb_vid_n1 $SH/tb_vid_n2 $SH/tb_vid_n3 $SH/tb_n_nah.exr
ende() { ue tauben/_pie_aus.py 60 >> $L; sleep 4; bash _lock.sh frei editor $N >> $L; trap - EXIT; }
trap ende EXIT
ue tauben/_pie_start.py >> $L; sleep 45
mit ue_t5_test.py '0, 900, "stellen"' >> $L; sleep 8
mit ue_t8_nah.py '"tb_n_nah", "boden", 3' >> $L; warte $SH/tb_n_nah.exr 20 >> $L
mit ue_t7_video.py '"n1", 0, 150, 420, 140, 900' >> $L; warte $SH/tb_vid_n1/zeiten.txt 35 >> $L
zeit 360 && { mit ue_t7_video.py '"n3", 3, 150, 480, 150, 1300, 1.3, 5.56' >> $L; warte $SH/tb_vid_n3/zeiten.txt 35 >> $L; }
zeit 450 && { mit ue_t9_rueck.py '"n2", 0, 130' >> $L; warte $SH/tb_vid_n2/f0129.png 25 >> $L; }
mit ue_t5_test.py '0, 900, "stop"' >> $L; ende
echo "== FERTIG $(date +%H:%M:%S)" >> $L; for v in n1 n3; do cat $SH/tb_vid_$v/clips.txt >> $L 2>/dev/null; echo >> $L; done
for v in n1 n2 n3; do d=$SH/tb_vid_$v; [ -f $d/f0020.png ] || continue
  r=$(python -c "import sys;z=[float(x) for x in open(sys.argv[1]).read().split()];print(round(min(30,len(z)/max(sum(z),.1)),2))" $d/zeiten.txt 2>/dev/null || echo 15)
  ffmpeg -v error -y -framerate $r -i $d/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 20 $SH/tb_nacht_$v.mp4
  ffmpeg -v error -y -i $d/f%04d.png -vf "select='not(mod(n,16))',scale=270:-1,tile=4x2" -frames:v 1 $SH/tb_nacht_$v.jpg; echo "$v $r fps" >> $L; done
cat $L

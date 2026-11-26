"""Andis' Splats deckender machen (2026-11-26).
Das scharfe Training verteilt die Fläche auf viele kleine, halbtransparente Schichten (Deckkraft Median 0,20; LUCA 1: 0,44,
MO/Carlos: 0,64). Im Spiel (Figur klein, wenige Splats je Pixel) schimmert dadurch Boden/Füll-Mesh durch: helle Sprenkel,
verwaschene Jacke, Löcher an Beinen und Silhouette. Jeder Splat bekommt die Deckkraft von k übereinanderliegenden Kopien:
a' = 1 - (1 - a)^k  (Farbe, Form, Reihenfolge bleiben; Skin-Datei passt weiter).
  python -I deckkraft_anheben.py <in.ply> <out.ply> <skill-scripts> [--k 2.5]"""
import sys
import numpy as np
ein, aus, skripte = sys.argv[1:4]
K = float(sys.argv[sys.argv.index('--k') + 1]) if '--k' in sys.argv else 2.5
sys.path.insert(0, skripte); import splat_werkzeug as SW
props, a = SW.lesen(ein)
i = props.index('opacity'); al = 1 / (1 + np.exp(-a[:, i].astype(np.float64)))
al2 = np.clip(1 - (1 - al) ** K, 1e-4, 1 - 1e-4)
a[:, i] = np.log(al2 / (1 - al2)).astype(a.dtype)
print(f'{len(a)} Splats, Deckkraft Median {np.median(al):.2f} -> {np.median(al2):.2f}, >0,8: {(al > .8).mean():.0%} -> {(al2 > .8).mean():.0%}')
SW.schreiben(aus, props, a)

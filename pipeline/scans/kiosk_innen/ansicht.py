import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, kl
k = sys.argv[1]; halb = float(sys.argv[2]); out = sys.argv[3]
props, a, s = kl.splat(k, 0.7, rad=halb * 1.5)
P = kl.SW.pos(props, a)[s]; C = kl.SW.farbe(props, a)[s]; g = kl.SW.groesse(props, a)[s]
s2 = g < np.percentile(g, 90); P, C = P[s2], C[s2]
m = np.median(P, 0); E = np.eye(3)
t = []
# Blick entlang +z mit oben=-y ; entlang +x mit oben=-y ; von oben (Blick entlang +y) 
t.append(kl.SW.bild(P, C, E[0], -E[1], E[2], m, halb, 700, 700, 1))
t.append(kl.SW.bild(P, C, -E[2], -E[1], E[0], m, halb, 700, 700, 1))
t.append(kl.SW.bild(P, C, E[0], E[2], E[1], m, halb, 700, 700, 1))
kl.SW.png(out, np.concatenate(t, 1))

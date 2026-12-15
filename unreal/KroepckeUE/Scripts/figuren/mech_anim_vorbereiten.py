# Mos mech.glb (web/assets/mech/mech.glb, Commit a71a1048) -> Scripts/spiel/mech_anim_daten.json für spiel/mech_anim.py.
# Läuft mit normalem Python + numpy (nicht in Unreal):  python mech_anim_vorbereiten.py <mech.glb> <ziel.json>
# Inhalt: Skelett (Ruhelage je Knochen, Eltern zuerst), alle Clips als 24-fps-Schlüsselbilder (nur Spuren, die von der Ruhelage
# abweichen), die vier Trick-Saltos wie carlos.js trickClip() und die Lauf-Vermessung wie carlos.js analyze().
# Koordinaten bleiben wie in three.js (Meter, Y oben, Figur schaut nach +Z, +X = links); mech_anim.py rechnet erst am Ende um.
import json, struct, sys, math, os
import numpy as np

SRC, DST = sys.argv[1], sys.argv[2]
raw = open(SRC, "rb").read()
n = struct.unpack("<I", raw[12:16])[0]
G = json.loads(raw[20:20 + n])
o = 20 + n; bl = struct.unpack("<I", raw[o:o + 4])[0]; BIN = raw[o + 8:o + 8 + bl]


def acc(i):
    a = G["accessors"][i]; bv = G["bufferViews"][a["bufferView"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    nc = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
    x = np.frombuffer(BIN, dtype=np.float32, count=a["count"] * nc, offset=off)
    return x.reshape(a["count"], nc).astype(np.float64) if nc > 1 else x.astype(np.float64)


# ---------- Skelett ----------
J = G["skins"][0]["joints"]
eltern = {}
for i, nd in enumerate(G["nodes"]):
    for c in nd.get("children", []): eltern[c] = i
reihe = []                                     # Eltern vor Kindern
offen = list(J)
while offen:
    for k in list(offen):
        p = eltern.get(k)
        if p not in J or p in reihe:
            reihe.append(k); offen.remove(k)
idx = {k: i for i, k in enumerate(reihe)}
bones = []
for k in reihe:
    nd = G["nodes"][k]; name = nd["name"]
    bones.append(dict(n=name, k=name.replace(".", ""), ue=name.replace(".", "_"), p=idx.get(eltern.get(k), -1),
                      t=nd.get("translation", [0, 0, 0]), r=nd.get("rotation", [0, 0, 0, 1])))
NB = len(bones)


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def qrot(q, v):
    x, y, z, w = q; u = np.array([x, y, z]); v = np.asarray(v, float)
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)


def slerp(a, b, t):
    d = float(np.dot(a, b))
    if d < 0: b = -b; d = -d
    if d > 0.9995: r = a + (b - a) * t; return r / np.linalg.norm(r)
    th = math.acos(d); s = math.sin(th)
    return a * (math.sin((1 - t) * th) / s) + b * (math.sin(t * th) / s)


def axis_angle(ax, ang):
    s = math.sin(ang / 2); return np.array([ax[0] * s, ax[1] * s, ax[2] * s, math.cos(ang / 2)])


# ---------- Clips (24 fps, alle Kanäle gleiche Zeiten) ----------
FPS = 24.0
clips = {}
for A in G["animations"]:
    name = A["name"].split("_", 1)[1]
    R = {}; T = {}; dur = 0.0; nfr = 0
    for c in A["channels"]:
        path = c["target"]["path"]
        if path == "scale": continue
        bi = idx[c["target"]["node"]]; smp = A["samplers"][c["sampler"]]
        tt = acc(smp["input"]); vv = acc(smp["output"]); dur = max(dur, float(tt[-1]))
        nf = int(round(float(tt[-1]) * FPS)) + 1; nfr = max(nfr, nf)
        # auf das 24-fps-Raster bringen (STEP/LINEAR wie three.js)
        grid = np.arange(nf) / FPS; out = np.zeros((nf, vv.shape[1]))
        for g, tg in enumerate(grid):
            m = np.searchsorted(tt, tg, side="right") - 1
            if m < 0: out[g] = vv[0]; continue
            if m >= len(tt) - 1 or smp.get("interpolation", "LINEAR") == "STEP": out[g] = vv[min(m, len(tt) - 1)]; continue
            u = (tg - tt[m]) / max(1e-9, tt[m + 1] - tt[m])
            out[g] = slerp(vv[m], vv[m + 1], u) if path == "rotation" else vv[m] + (vv[m + 1] - vv[m]) * u
        rest = np.array(bones[bi]["r" if path == "rotation" else "t"], float)
        if path == "rotation":
            for g in range(1, nf):                                  # Vorzeichen stetig
                if np.dot(out[g], out[g - 1]) < 0: out[g] = -out[g]
            dev = max(min(np.abs(f - rest).max(), np.abs(f + rest).max()) for f in out)
        else:
            dev = np.abs(out - rest).max()
        if dev < 2e-5: continue
        konst = np.abs(out - out[0]).max() < 2e-5
        (R if path == "rotation" else T)[bi] = out[:1] if konst else out
    clips[name] = dict(dur=dur, n=nfr, R=R, T=T)
print("Clips", {k: (round(v["dur"], 2), v["n"], len(v["R"]), len(v["T"])) for k, v in clips.items()})

# ---------- Trick-Saltos aus dem Rückwärtssalto (carlos.js trickClip) ----------
SP = idx[[k for k in reihe if G["nodes"][k]["name"] == "spine"][0]]
bf = clips.get("Backflip"); tr = bf["R"][SP] if bf else []          # nur Figuren mit Salto-Clip (Mech)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
arten = {"front": lambda th, u: axis_angle(X, -th), "sideL": lambda th, u: axis_angle(Z, th), "sideR": lambda th, u: axis_angle(Z, -th),
         "twist": lambda th, u: qmul(axis_angle(X, th), axis_angle(Y, 2 * math.pi * sm(0.18, 0.86, u)))}
q0 = tr[0] if bf else None; q0i = np.array([-q0[0], -q0[1], -q0[2], q0[3]]) if bf else None
for art, dreh in (arten.items() if bf else []):
    out = np.zeros_like(tr); thP = 0.0; prev = None
    for k in range(len(tr)):
        d = qmul(tr[k], q0i); th = 2 * math.atan2(d[0], d[3])
        while th - thP > math.pi: th -= 2 * math.pi
        while th - thP < -math.pi: th += 2 * math.pi
        thP = th
        rest = qmul(axis_angle(X, -th), d)
        q = qmul(qmul(dreh(th, k / (len(tr) - 1)), rest), q0)
        if prev is not None and np.dot(q, prev) < 0: q = -q
        prev = q; out[k] = q
    R2 = dict(bf["R"]); R2[SP] = out
    clips["Backflip_" + art] = dict(dur=bf["dur"], n=bf["n"], R=R2, T=bf["T"])


# ---------- Vorwärtskinematik + Lauf-Vermessung (carlos.js analyze) ----------
def pose(clip, t):
    c = clips[clip]; f = min(c["n"] - 1, t * FPS); a = int(f); u = f - a; b = min(c["n"] - 1, a + 1)
    lq = []; lt = []
    for i, B in enumerate(bones):
        r = c["R"].get(i); tt = c["T"].get(i)
        if r is None: q = np.array(B["r"], float)
        elif len(r) == 1: q = r[0]
        else: q = slerp(r[a], r[b], u)
        if tt is None: p = np.array(B["t"], float)
        elif len(tt) == 1: p = tt[0]
        else: p = tt[a] + (tt[b] - tt[a]) * u
        lq.append(q); lt.append(p)
    wq = [None] * NB; wp = [None] * NB
    for i, B in enumerate(bones):
        if B["p"] < 0: wq[i] = lq[i]; wp[i] = lt[i]
        else: wq[i] = qmul(wq[B["p"]], lq[i]); wp[i] = wp[B["p"]] + qrot(wq[B["p"]], lt[i])
    return wq, wp


bi = {B["k"]: i for i, B in enumerate(bones)}


def analyze(clip):
    dur = clips[clip]["dur"]; N = 60; L = []; R = []; H = []
    for i in range(N + 1):
        t = min(dur - 1e-4, i / N * dur); wq, wp = pose(clip, t)
        L.append(wp[bi["footL"]]); R.append(wp[bi["footR"]]); H.append(wp[bi["spine"]])
    minY = min(min(p[1] for p in L), min(p[1] for p in R)); speeds = []; best = -1e9; bestI = 0
    for i in range(N):
        dt = dur / N
        for F in (L, R):
            if F[i][1] < minY + 0.035 and F[i + 1][1] < minY + 0.035: speeds.append((F[i][2] - F[i + 1][2]) / dt)
        d = L[i][2] - R[i][2]
        if d > best: best = d; bestI = i
    speeds.sort(); med = speeds[len(speeds) >> 1] if speeds else 0.0
    return dict(dur=dur, speed=med, cycle=max(0.3, med * dur), offset=bestI / N, rootMotion=float(H[N][2] - H[0][2]), stride=float(best))


loco = {k: analyze(k) for k in ("Walk", "Run", "Sneak")}
print("Lauf", {k: {a: round(b, 3) for a, b in v.items()} for k, v in loco.items()})
wq0, wp0 = pose("Idle_Breathing", 0.0)
ruhe_q, ruhe_p = [], []                         # Ruhelage (Bindpose) in Modellkoordinaten -> Umrechnung nach Unreal
for i, B in enumerate(bones):
    q = np.array(B["r"], float); p = np.array(B["t"], float)
    if B["p"] < 0: ruhe_q.append(q); ruhe_p.append(p)
    else: ruhe_q.append(qmul(ruhe_q[B["p"]], q)); ruhe_p.append(ruhe_p[B["p"]] + qrot(ruhe_q[B["p"]], p))


def r4(a): return [round(float(x), 5) for x in np.asarray(a).ravel()]


daten = dict(quelle=os.path.basename(SRC), fps=FPS, bones=bones,
             ruhe_q=[r4(q) for q in ruhe_q], ruhe_p=[r4(p) for p in ruhe_p], loco=loco,
             clips={k: dict(dur=v["dur"], n=v["n"], R={str(b): r4(a) for b, a in v["R"].items()}, T={str(b): r4(a) for b, a in v["T"].items()})
                    for k, v in clips.items()})
json.dump(daten, open(DST, "w"), separators=(",", ":"))
import os
print("geschrieben", DST, round(os.path.getsize(DST) / 1e6, 2), "MB", "Knochen", NB)

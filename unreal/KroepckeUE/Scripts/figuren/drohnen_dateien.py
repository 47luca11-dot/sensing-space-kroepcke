"""Erzeugt die Import-Dateien für Mos Drohnen (web/js/drohnen.js, alarm.js, fang.js, Branch mohammad/mech-figur) nach
Import/drohne/:  drohne.glb (Mos Modell, per git lfs geholt), Hilfsmeshes als glTF (offener Lichtkegel, offener Zylinder,
Ringfläche, Achsen-Probe) und die Töne als WAV (Summen, Erfassungston, Piepen) – nachgebaut nach Mos WebAudio-Synth.
Aufruf (normales Python mit numpy):  python drohnen_dateien.py
Danach im Editor: drohnen_bauen.py."""
import os, sys, json, struct, math, subprocess
import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HIER, "..", ".."))
REPO = os.path.abspath(os.path.join(PROJ, "..", ".."))           # output/hannover (Git-Repo)
ZIEL = os.path.join(PROJ, "Import", "drohne")
ZWEIG = "origin/mohammad/mech-figur"
RATE = 48000


def glb_holen(name):
    roh = subprocess.run(["git", "-C", REPO, "show", "%s:web/assets/drohne/%s" % (ZWEIG, name)], capture_output=True, check=True).stdout
    if roh.startswith(b"version https://git-lfs"):
        roh = subprocess.run(["git", "-C", REPO, "lfs", "smudge"], input=roh, capture_output=True, check=True).stdout
    assert roh[:4] == b"glTF", name
    open(os.path.join(ZIEL, name), "wb").write(roh)
    return len(roh)


# ---------------- Hilfsmeshes (glTF, Meter, +Y oben wie three.js) ----------------
def gltf_schreiben(pfad, name, pos, uv, idx):
    pos = np.asarray(pos, np.float32); uv = np.asarray(uv, np.float32); idx = np.asarray(idx, np.uint32)
    # Normalen aus den Dreiecken
    nor = np.zeros_like(pos)
    a, b, c = pos[idx[0::3]], pos[idx[1::3]], pos[idx[2::3]]
    fn = np.cross(b - a, c - a)
    for k in range(3): np.add.at(nor, idx[k::3], fn)
    nor /= np.maximum(1e-9, np.linalg.norm(nor, axis=1))[:, None]
    blobs = [pos.tobytes(), nor.tobytes(), uv.tobytes(), idx.tobytes()]
    off = []; o = 0
    for bl in blobs: off.append(o); o += (len(bl) + 3) // 4 * 4
    binr = b"".join(bl + b"\0" * ((len(bl) + 3) // 4 * 4 - len(bl)) for bl in blobs)
    j = {"asset": {"version": "2.0", "generator": "drohnen_dateien.py"}, "scene": 0, "scenes": [{"nodes": [0]}],
         "nodes": [{"mesh": 0, "name": name}],
         "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3}]}],
         "buffers": [{"byteLength": len(binr)}],
         "bufferViews": [{"buffer": 0, "byteOffset": off[i], "byteLength": len(blobs[i])} for i in range(4)],
         "accessors": [
             {"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
             {"bufferView": 1, "componentType": 5126, "count": len(pos), "type": "VEC3"},
             {"bufferView": 2, "componentType": 5126, "count": len(pos), "type": "VEC2"},
             {"bufferView": 3, "componentType": 5125, "count": len(idx), "type": "SCALAR"}]}
    js = json.dumps(j).encode(); js += b" " * ((4 - len(js) % 4) % 4)
    glb = b"glTF" + struct.pack("<II", 2, 12 + 8 + len(js) + 8 + len(binr)) + struct.pack("<I", len(js)) + b"JSON" + js + struct.pack("<I", len(binr)) + b"BIN\0" + binr
    open(pfad, "wb").write(glb)


def rohr(r0, r1, y0, y1, n=48, beidseitig=False):
    # beidseitig=False: Materialien sind zweiseitig; doppelte Dreiecke auf denselben Vertices löschen die Normalen aus (-> N = 0)
    """offener Mantel um die Y-Achse: Radius r0 bei y0 (v=0) bis r1 bei y1 (v=1); u = Umfang 0..1"""
    pos, uv, idx = [], [], []
    for i in range(n + 1):
        a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a)
        pos += [(r0 * c, y0, r0 * s), (r1 * c, y1, r1 * s)]; uv += [(i / n, 0.0), (i / n, 1.0)]
    for i in range(n):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        idx += [a, c, b, b, c, d]
        if beidseitig: idx += [a, b, c, b, d, c]
    return pos, uv, idx


def flaeche():
    """Quadrat 2 x 2 m in der XZ-Ebene (Ring per Material), Normale +Y"""
    pos = [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)]; uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    return pos, uv, [0, 2, 1, 0, 3, 2]


def probe():
    """Achsen-Probe: Quader x 0..0,1 / y 0..0,2 / z 0..0,3 -> die UE-Bounds zeigen Achsen und Vorzeichen des Imports"""
    X, Y, Z = 0.1, 0.2, 0.3
    pos = [(x, y, z) for x in (0, X) for y in (0, Y) for z in (0, Z)]
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    idx = []
    for a, b, c, d in q: idx += [a, b, c, a, c, d]
    return pos, [(0, 0)] * 8, idx


# ---------------- Töne ----------------
def wav(pfad, x, rate=RATE):
    x = np.clip(x, -1, 1); d = (x * 32767).astype("<i2").tobytes()
    kopf = b"RIFF" + struct.pack("<I", 36 + len(d)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) + b"data" + struct.pack("<I", len(d))
    open(pfad, "wb").write(kopf + d)


def saege(f, t): return 2 * ((t * f) % 1.0) - 1
def recht(f, t): return np.sign(np.sin(2 * np.pi * f * t))


def tiefpass(x, fc, q=2.5, rate=RATE):
    """Biquad-Tiefpass (RBJ) wie BiquadFilterNode"""
    w = 2 * math.pi * fc / rate; al = math.sin(w) / (2 * q); cw = math.cos(w)
    b0, b1, b2 = (1 - cw) / 2, 1 - cw, (1 - cw) / 2; a0, a1, a2 = 1 + al, -2 * cw, 1 - al
    y = np.zeros_like(x); x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        v = (b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0
        x2, x1, y2, y1 = x1, x[i], y1, v; y[i] = v
    return y


def summen():
    """_summen(): Säge 78 Hz + Rechteck 156,7 Hz (Schwebung) + Sinus 311 Hz, Tiefpass 520 Hz, Tremolo 7,5 Hz.
    Nahtlos schleifbar: Länge = ganze Zahl von Perioden (2 s: 78*2, 7,5*2 ganzzahlig; 156,7 -> 156,5 Hz)"""
    T = 2.0; t = np.arange(int(RATE * T)) / RATE
    x = saege(78, t) + 0.35 * recht(156.5, t) + 0.25 * np.sin(2 * np.pi * 311 * t)
    vor = np.concatenate([x[-RATE // 10:], x])                      # Filter einschwingen lassen -> Schleifennaht ohne Knack
    x = tiefpass(vor, 520)[RATE // 10:]
    x = x * (0.75 + 0.25 * np.sin(2 * np.pi * 7.5 * t))
    return 0.55 * x / np.max(np.abs(x))


def lockton(dauer=0.75):
    """_lockTon(): Sinus 620 -> 1250 Hz exponentiell über DR.erfassen, Einblenden 50 ms, danach weiter steigend gehalten"""
    t = np.arange(int(RATE * (dauer + 0.25))) / RATE
    f = np.where(t < dauer, 620 * (1250 / 620) ** (t / dauer), 1250.0)
    ph = 2 * np.pi * np.cumsum(f) / RATE
    g = np.clip(t / 0.05, 0, 1) * np.clip((dauer + 0.25 - t) / 0.05, 0, 1)
    return 0.6 * g * np.sin(ph)


def piep():
    """_piep(): drei Rechteck-Pieps 1320/1320/1760 Hz (je 0,1 s) + leiser Dreieck-Nachhall 990 Hz"""
    t = np.arange(int(RATE * 0.55)) / RATE; x = np.zeros_like(t)
    for f, t0 in ((1320, 0), (1320, 0.13), (1760, 0.26)):
        m = (t >= t0) & (t < t0 + 0.1)
        hull = np.clip((t - t0) / 0.01, 0, 1) * np.clip((t0 + 0.1 - t) / 0.02, 0, 1)
        x += np.where(m, 0.28 * hull * recht(f, t), 0)
    tri = 2 * np.abs(2 * ((t * 990) % 1) - 1) - 1
    x += 0.06 * np.exp(-t / 0.08) * tri
    return 1.6 * x


def main():
    os.makedirs(ZIEL, exist_ok=True)
    for n in ("drohne.glb", "drohne_fern.glb"): print(n, glb_holen(n), "Bytes")
    # Lichtkegel: Spitze im Ursprung, Öffnung nach -Y, Länge 1, Radius 1 (wie ConeGeometry nach translate)
    gltf_schreiben(os.path.join(ZIEL, "kegel.glb"), "Kegel", *rohr(0.0, 1.0, 0.0, -1.0, 40))
    # offener Zylinder Y 0..1, Radius 1 (Fang-Säule; Strahl = derselbe, schmal skaliert)
    gltf_schreiben(os.path.join(ZIEL, "zylinder.glb"), "Zylinder", *rohr(1.0, 1.0, 0.0, 1.0, 48))
    gltf_schreiben(os.path.join(ZIEL, "flaeche.glb"), "Flaeche", *flaeche())
    gltf_schreiben(os.path.join(ZIEL, "probe.glb"), "Probe", *probe())
    wav(os.path.join(ZIEL, "drohne_summen.wav"), summen())
    wav(os.path.join(ZIEL, "drohne_lock.wav"), lockton())
    wav(os.path.join(ZIEL, "drohne_piep.wav"), piep())
    for f in sorted(os.listdir(ZIEL)): print(" ", f, os.path.getsize(os.path.join(ZIEL, f)))


if __name__ == "__main__":
    main()

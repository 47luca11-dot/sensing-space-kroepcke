# 16.12.2026 (Luca: "komische Regale, die den Arkadengang blockieren"): raeumt den Arkadengang des Europa-Hauses in den Kachel-GLBs frei.
#  1. kroepcke_nah_b0: Reste der alten Vitrinen (waagerechte Regalboeden, Ware, Schilder), alles ueber 0,5 m ueber dem Gehweg
#  2. kroepcke_nah_p0 / _pu / fuellboden_kroepcke: alter Boden unter dem neuen, glatten Arkadenpflaster (bau_europahaus.py: boden_glaetten)
# Mehrfach ausfuehrbar. Sicherung: Saved/sicherung/2026-12-16_vor_arkade. Danach ue_arkade_import.py im Editor.
#   uv run --no-project --python 3.11 --with numpy python arkade_frei.py
import json, os, struct
import numpy as np
IMP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../Import"))
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {"SCALAR": 1, "VEC3": 3}

def lokal(P):      # Spielframe (x, y, z) -> x entlang der Arkade (Sued -> Nord), y ins Haus, z ueber Gehweg; wie bau_europahaus.py
    dx, dz = P[..., 0] + 46.66, P[..., 2] - 21.57
    return np.stack([0.2250 * dx - 0.9743 * dz, -0.9743 * dx - 0.2250 * dz, P[..., 1] - 0.20], -1)

def regale(C): return (C[:, 0] > -1) & (C[:, 0] < 24) & (C[:, 1] > -1.5) & (C[:, 1] < 9) & (C[:, 2] > 0.5) & (C[:, 2] < 6)
def altboden(C): return (C[:, 0] > -1.2) & (C[:, 0] < 17.6 + 0.181 * np.maximum(C[:, 1], 0)) & (C[:, 1] > -1.7) & (C[:, 1] < np.where((C[:, 0] > 15.5) & (C[:, 0] < 16.9), 3.95, 3.6)) & (C[:, 2] < 0.5) & (C[:, 2] > -1.2)

def schneiden(datei, regel):
    f = os.path.join(IMP, datei); b = open(f, "rb").read(); jl = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + jl]); B = bytearray(b[20 + jl + 8:])
    def lies(ai):
        a = J["accessors"][ai]; v = J["bufferViews"][a["bufferView"]]; t = np.dtype(CT[a["componentType"]]); n = NC[a["type"]]; s = v.get("byteStride", t.itemsize * n)
        r = np.frombuffer(bytes(B), np.uint8, s * (a["count"] - 1) + t.itemsize * n, v.get("byteOffset", 0) + a.get("byteOffset", 0))
        return np.lib.stride_tricks.as_strided(r, (a["count"], t.itemsize * n), (s, 1)).copy().view(t).reshape(-1, n)
    weg = ges = 0
    for m in J["meshes"]:
        for p in m["primitives"]:
            P = lies(p["attributes"]["POSITION"]).astype(float); I = lies(p["indices"]).reshape(-1, 3).astype(np.int64)
            k = regel(lokal(P[I]).mean(1)); ges += len(I)
            if not k.any(): continue
            weg += int(k.sum()); neu = I[~k].reshape(-1).astype(np.uint32)
            if not len(neu): neu = np.zeros(3, np.uint32)      # leeres Teil: ein entartetes Dreieck, Materialplatz bleibt erhalten
            while len(B) % 4: B.append(0)
            J["bufferViews"].append({"buffer": 0, "byteOffset": len(B), "byteLength": neu.nbytes, "target": 34963}); B += neu.tobytes()
            J["accessors"].append({"bufferView": len(J["bufferViews"]) - 1, "componentType": 5125, "count": len(neu), "type": "SCALAR"}); p["indices"] = len(J["accessors"]) - 1
    if weg:
        while len(B) % 4: B.append(0)
        J["buffers"][0]["byteLength"] = len(B); js = json.dumps(J, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
        with open(f + ".neu", "wb") as d: d.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(B)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(B), 0x004E4942) + B)
        os.replace(f + ".neu", f)
    print("%s: %d von %d Dreiecken entfernt" % (datei, weg, ges))

if __name__ == "__main__":
    schneiden("kroepcke_nah_b0.glb", regale)
    for d in ("kroepcke_nah_p0.glb", "kroepcke_nah_pu.glb", "fuellboden/fuellboden_kroepcke.glb"): schneiden(d, altboden)

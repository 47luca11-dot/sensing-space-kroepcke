# meshes_prep.py (16.12.2026): tastet alle im Spiel sichtbaren Meshes ab (Dachaufbauten, Fenster, umgebaute Häuser), damit im Holo-Modus auch dort Punkte stehen,
# wo die alte Browser-Wolke keine hat (Luca: „die ganzen Detaildinger auf den Dächern und die Fenster sollen auch aus Punkten bestehen“).
# Eingabe GS_Test/Import/holo5/szene.json (Bauteilliste aus dem laufenden Spiel: szene_liste.txt über effekte/t.sh datei), Ausgabe meshes.npz. Danach punkte_prep.py
import numpy as np, json, struct, os, glob, io, time, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
H = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal"; OUT = os.path.join(H, "GS_Test", "Import", "holo5"); IMP = os.path.join(H, "KroepckeUE", "Import")
ZONEN = ((96, 32.0), (160, 8.0), (320, 2.2), (560, 0.6), (900, 0.2)); SONNE = np.array([0.42, 0.80, 0.43]); rng = np.random.default_rng(11); t0 = time.time()
WEG = ("innen_", "stoff_", "bild_", "topf", "pflanze", "moebel_dunkel"); TYP = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32, 5120: np.int8, 5122: np.int16}
KOMP = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)


def lesen(f):
    """-> Liste (Dreiecke n,3,3 in glTF-Achsen m, UV n,3,2 oder None, Material-Eintrag)"""
    b = open(f, "rb").read(); m = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + m]); bo = 20 + m + 8; bild = {}
    def acc(i):
        a = j["accessors"][i]; k = KOMP[a["type"]]; v = j["bufferViews"][a["bufferView"]]; t = np.dtype(TYP[a["componentType"]]); o = bo + v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride") or t.itemsize * k
        r = np.frombuffer(b, t, a["count"] * k, o).reshape(-1, k) if s == t.itemsize * k else np.ndarray((a["count"], k), t, b, o, (s, t.itemsize))
        return r / np.iinfo(t).max if a.get("normalized") else r
    def textur(i):
        if i not in bild:
            try:
                v = j["bufferViews"][j["images"][j["textures"][i]["source"]]["bufferView"]]; o = bo + v.get("byteOffset", 0); im = Image.open(io.BytesIO(b[o:o + v["byteLength"]])); im.draft("RGB", (512, 512)); im = im.convert("RGB"); im.thumbnail((512, 512)); bild[i] = (np.asarray(im) / 255.0) ** 2.2 @ np.array([.2126, .7152, .0722])
            except Exception as e: bild[i] = None
        return bild[i]
    def mat(p):
        M = j.get("materials", [{}])[p["material"]] if "material" in p else {}; q = M.get("pbrMetallicRoughness", {}); c = q.get("baseColorFactor", (1, 1, 1, 1)); t = q.get("baseColorTexture"); n = M.get("name", "").lower()
        return dict(n=n, lum=c[0] * .2126 + c[1] * .7152 + c[2] * .0722, tex=textur(t["index"]) if t else None, glas="glas" in n or "KHR_materials_transmission" in M.get("extensions", {}) or (M.get("alphaMode") == "BLEND"), licht=max(M.get("emissiveFactor", (0,))) > .3)
    L = []
    def geh(i, W):
        nd = j["nodes"][i]; Q = np.eye(4)
        if "matrix" in nd: Q = np.array(nd["matrix"]).reshape(4, 4).T
        else:
            x, y, z, w = nd.get("rotation", (0, 0, 0, 1)); Q[:3, :3] = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]) * np.array(nd.get("scale", (1, 1, 1))); Q[:3, 3] = nd.get("translation", (0, 0, 0))
        W = W @ Q
        if "mesh" in nd:
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                M = mat(p)
                if M["n"].startswith(WEG): continue
                v = (acc(p["attributes"]["POSITION"]).astype(np.float64) @ W[:3, :3].T + W[:3, 3]).astype(np.float32); ix = acc(p["indices"]).ravel() if "indices" in p else np.arange(len(v))
                uv = acc(p["attributes"]["TEXCOORD_0"]).astype(np.float32)[ix].reshape(-1, 3, 2) if M["tex"] is not None and "TEXCOORD_0" in p["attributes"] else None; L.append((v[ix].reshape(-1, 3, 3), uv, M))
        for c in nd.get("children", []): geh(c, W)
    for w in j["scenes"][j.get("scene", 0)]["nodes"]: geh(w, np.eye(4))
    return L


def dichte(r): d = np.zeros(len(r)); [d.__setitem__(r < R, v) for R, v in reversed(ZONEN)]; return d


AP, AN, AL, AR, AG = [], [], [], [], []


def ablegen(P, N, lum, dt, glas):
    """dt = Dichte, mit der abgetastet wurde; weiter außen wird ausgedünnt"""
    d = dichte(np.hypot(P[:, 0], P[:, 2])); rh = rng.random(len(P)) * dt; m = rh < d
    AP.append(P[m][:, [0, 2, 1]].astype(np.float32)); AN.append(N[m][:, [0, 2, 1]].astype(np.float32)); AL.append(np.broadcast_to(lum, len(P))[m].astype(np.float32)); AR.append(rh[m].astype(np.float32)); AG.append(np.full(int(m.sum()), glas, bool)); return int(m.sum())


def abtasten(T, uv, M):
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; n = np.cross(e1, e2); a = np.linalg.norm(n, axis=1); n = n / np.maximum(a, 1e-12)[:, None]; a = a / 2
    c = T.mean(1); rr = np.hypot(c[:, 0], c[:, 2]) - np.linalg.norm(T - c[:, None], axis=2).max(1); dt = dichte(np.maximum(rr, 0)); z = np.floor(a * dt + rng.random(len(a))).astype(int); i = np.repeat(np.arange(len(T)), z); ges = 0
    for s in range(0, len(i), 4000000):
        k = i[s:s + 4000000]; u, v = rng.random((2, len(k))); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; P = T[k, 0] + e1[k] * u[:, None] + e2[k] * v[:, None]; N = n[k]
        if M["glas"]: hell = 0.40 + 0.32 * rng.random(len(k)) ** 2
        else:
            l = np.full(len(k), M["lum"], np.float32)
            if uv is not None:
                q = uv[k, 0] + (uv[k, 1] - uv[k, 0]) * u[:, None] + (uv[k, 2] - uv[k, 0]) * v[:, None]; q = q - np.floor(q); t = M["tex"]; l = l * t[np.minimum((q[:, 1] * t.shape[0]).astype(int), t.shape[0] - 1), np.minimum((q[:, 0] * t.shape[1]).astype(int), t.shape[1] - 1)]
            hell = np.clip((np.maximum(l, .03) * (0.38 + 0.75 * np.clip(N @ SONNE, 0, 1)) * 1.7) ** (1 / 2.2), 0.24, 1) * (0.85 + 0.3 * rng.random(len(k)))
            if M["licht"]: hell = np.maximum(hell, .9)
        ges += ablegen(P, N, np.clip(hell, 0, 1), dt[k], M["glas"])
    # scharfe Kanten (Gesimse, Rahmen, Aufbauten): als Punktreihen lesbar, dafür keine gezeichneten Konturen mehr
    g = (rr < 200) & (a > 1e-5)
    if g.any() and not M["glas"] and not any(w in M["n"] for w in ("asphalt", "pflaster", "platten", "gras")):
        S = T[g]; ns = n[g]; q = np.round(S.reshape(-1, 3) * 500).astype(np.int64) + 2000000; key = (q[:, 0] * 4000037 + q[:, 1]) * 4000037 + q[:, 2]; _, vi = np.unique(key, return_inverse=True); vi = vi.reshape(-1, 3)
        E = np.concatenate([vi[:, [0, 1]], vi[:, [1, 2]], vi[:, [2, 0]]]); tri = np.tile(np.arange(len(S)), 3); A0 = np.concatenate([S[:, 0], S[:, 1], S[:, 2]]); A1 = np.concatenate([S[:, 1], S[:, 2], S[:, 0]]); E.sort(1); ek = E[:, 0] * (vi.max() + 1) + E[:, 1]
        o = np.argsort(ek, kind="stable"); ek = ek[o]; neu = np.r_[True, ek[1:] != ek[:-1]]; st = np.flatnonzero(neu); nz = np.diff(np.r_[st, len(ek)]); x0 = o[st]; x1 = o[np.minimum(st + 1, len(o) - 1)]; cs = (ns[tri[x0]] * ns[tri[x1]]).sum(1); sch = (nz == 1) | ((nz >= 2) & (cs < 0.80)); x0, x1 = x0[sch], x1[sch]
        B0, B1 = A0[x0], A1[x0]; ln = np.linalg.norm(B1 - B0, axis=1); w = ln > 0.12; x0, x1, B0, B1, ln = x0[w], x1[w], B0[w], B1[w], ln[w]
        if len(ln):
            me = (B0 + B1) / 2; de = dichte(np.maximum(np.hypot(me[:, 0], me[:, 2]) - ln / 2, 0)); zl = ln * de * 0.16; zl *= min(1.0, max(0.8 * ges, 40) / max(zl.sum(), 1)); z = np.floor(zl + rng.random(len(ln))).astype(int); k = np.repeat(np.arange(len(ln)), z); P = B0[k] + (B1 - B0)[k] * rng.random((len(k), 1)); N = ns[tri[x0]][k] + ns[tri[x1]][k]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
            ges += ablegen(P, N, 0.60 + 0.30 * rng.random(len(k)), de[k], False)
    return ges


D = json.load(open(os.path.join(OUT, "szene.json"))); G = {os.path.basename(f)[:-4].lower(): f for f in glob.glob(IMP + "/**/*.glb", recursive=True)}; S = {}
for d in D:
    if "m" not in d or any(x in d["m"] for x in ("/Baeume/", "/Drohnen/", "/Roller/", "EditorMeshes", "BasicShapes", "/Moebel/baumgitter")) or d["hid"] or not d["vis"]: continue
    q = next((x.lower() for x in reversed(d["m"].split(".")[0].split("/")[:-1]) if x.lower() in G), None)
    if q is None: print("ohne Quelle", d["m"]); continue
    S.setdefault(q, {})[tuple(d["t"])] = 1
for nr, (q, ts) in enumerate(sorted(S.items())):
    try: L = lesen(G[q])
    except Exception as e: print("FEHLER", q, repr(e)); continue
    n = 0
    for t in ts:
        c, s = np.cos(np.radians(t[5])), np.sin(np.radians(t[5]))
        for T, uv, M in L:
            if any(abs(a - b) > 1e-4 for a, b in zip(t, (0, 0, 0, 0, 0, 0, 1, 1, 1))):         # UE-Transform (cm, Drehung um z) in glTF-Achsen (x, z oben = y)
                X, Y, Z = T[..., 0] * t[6], T[..., 2] * t[7], T[..., 1] * t[8]; T = np.stack([X * c - Y * s + t[0] / 100, Z + t[2] / 100, X * s + Y * c + t[1] / 100], -1).astype(np.float32)
            n += abtasten(T, uv, M)
    if nr % 25 == 0: print(nr, q, len(L), n, "gesamt", sum(map(len, AP)), "%.0f s" % (time.time() - t0), flush=True)
P, N, L, R, Gl = (np.concatenate(x) for x in (AP, AN, AL, AR, AG)); np.savez(os.path.join(OUT, "meshes.npz"), P=P, N=np.round(N * 127).astype(np.int8), L=L, R=R, G=Gl)
r = np.hypot(P[:, 0], P[:, 1]); print("Punkte", len(P), "Glas", int(Gl.sum()), "je Zone", [int(((r >= a) & (r < b)).sum()) for a, b in ((0, 96), (96, 160), (160, 320), (320, 560), (560, 900))], "%.0f s" % (time.time() - t0))

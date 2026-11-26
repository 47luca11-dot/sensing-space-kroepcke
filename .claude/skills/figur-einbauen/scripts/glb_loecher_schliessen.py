"""Löcher im Füll-Mesh einer Spielfigur schließen, direkt im GLB (2026-11-26).

Die Füll-Meshes von LUCA 2 (164 offene Kanten), MO (283), LUCA 1 (26), Carlos (48) hatten echte Randlöcher -> im Spiel sah man
beim Gehen durch die Beine. Jede Randschleife (Positionen verschweißt, glTF teilt Ecken an Nähten) wird als Fächer aus ihren
eigenen Ecken trianguliert (keine neuen Ecken -> Skin-Gewichte, Farben, Morphs bleiben gültig), Orientierung passend zu den
Nachbarflächen. Index-Puffer wird neu angehängt, der Rest des GLB bleibt bit-gleich.

  python glb_loecher_schliessen.py <in.glb> <out.glb>
"""
import sys, json, struct
import numpy as np

ein, aus = sys.argv[1:3]
glb = open(ein, 'rb').read()
jl = struct.unpack_from('<I', glb, 12)[0]; js = json.loads(glb[20:20 + jl])
bl = struct.unpack_from('<I', glb, 20 + jl)[0]; binc = bytearray(glb[28 + jl:28 + jl + bl])
def acc(i):
    ac = js['accessors'][i]; bv = js['bufferViews'][ac['bufferView']]
    dt = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}[ac['componentType']]
    k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[ac['type']]
    return np.frombuffer(bytes(binc), dt, ac['count'] * k, bv.get('byteOffset', 0) + ac.get('byteOffset', 0)).reshape(ac['count'], k)

gesamt = 0
for m in js['meshes']:
    for pr in m['primitives']:
        if 'indices' not in pr: continue
        I = acc(pr['indices']).reshape(-1, 3).astype(np.int64); V = acc(pr['attributes']['POSITION']).astype(np.float64)
        _, w = np.unique(np.round(V / 1e-5).astype(np.int64), axis=0, return_inverse=True); w = w.ravel()
        rep = np.zeros(w.max() + 1, np.int64); rep[w] = np.arange(len(w))          # ein Original-Index je verschweißter Position
        W3 = w[I]
        he = np.concatenate([W3[:, [0, 1]], W3[:, [1, 2]], W3[:, [2, 0]]])        # gerichtete Halbkanten
        key = lambda a, b: a * 10**8 + b
        alle = set(key(he[:, 0], he[:, 1]).tolist())
        rand = [(a, b) for a, b in he.tolist() if key(b, a) not in alle]          # Halbkante ohne Gegenstück = Rand
        nxt = {}
        for a, b in rand: nxt.setdefault(b, []).append(a)                         # Loch läuft entgegen der Randkanten: b -> a
        besucht = set(); neu = []; schleifen = 0; lang = []
        for a0, b0 in rand:
            if (a0, b0) in besucht: continue
            loop = [b0]; cur = b0; ok = False
            for _ in range(5000):
                c = nxt.get(cur)
                if not c: break
                n_ = c[0]
                besucht.add((n_, cur))
                if n_ == loop[0]: ok = True; break
                loop.append(n_); cur = n_
            if not ok or len(loop) < 3: continue
            schleifen += 1; lang.append(len(loop))
            for i in range(1, len(loop) - 1):
                neu.append([rep[loop[0]], rep[loop[i]], rep[loop[i + 1]]])
        if not neu: continue
        I2 = np.vstack([I, np.array(neu, np.int64)])
        dt = np.uint32 if I2.max() > 65535 else np.uint16; ct = 5125 if dt == np.uint32 else 5123
        data = I2.astype(dt).tobytes()
        while len(binc) % 4: binc.append(0)
        off = len(binc); binc.extend(data)
        js['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data), 'target': 34963})
        js['accessors'].append({'bufferView': len(js['bufferViews']) - 1, 'componentType': ct, 'count': int(I2.size), 'type': 'SCALAR'})
        pr['indices'] = len(js['accessors']) - 1
        gesamt += len(neu)
        print(f'{m.get("name")}: {len(rand)} Randkanten, {schleifen} Löcher geschlossen (Größe {min(lang)}–{max(lang)} Kanten), {len(neu)} neue Dreiecke')
while len(binc) % 4: binc.append(0)
js['buffers'][0]['byteLength'] = len(binc)
jb = json.dumps(js, separators=(',', ':')).encode()
while len(jb) % 4: jb += b' '
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(jb) + 8 + len(binc)) + struct.pack('<II', len(jb), 0x4E4F534A) + jb + struct.pack('<II', len(binc), 0x004E4942) + bytes(binc)
open(aus, 'wb').write(out); print('fertig', aus, gesamt, 'Dreiecke')

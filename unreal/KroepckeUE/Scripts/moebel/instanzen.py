# Instanzen aus web/assets/city/ground/furniture.glb (EXT_mesh_gpu_instancing) fuer die 5 Kernkacheln -> moebel_instanzen.json
import json, struct, sys
import numpy as np
SRC = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\web\assets\city\ground\furniture.glb"
b = open(SRC, 'rb').read(); l = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + l]); BIN = 20 + l + 8
def acc(i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]; n = {'VEC3': 3, 'VEC4': 4, 'SCALAR': 1}[a['type']]
    off = BIN + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(b[off:off + a['count'] * n * 4], dtype='<f4').reshape(a['count'], n)
NIMM = ('lamp_lantern', 'lamp_mast', 'bollard', 'postbox', 'bike_stand', 'litfass', 'bench', 'bin', 'shelter', 'stop_sign', 'cabinet')
out = {}
for nd in j['nodes']:
    nm = nd.get('name'); ext = nd.get('extensions', {}).get('EXT_mesh_gpu_instancing')
    if nm not in NIMM or not ext: continue
    T = acc(ext['attributes']['TRANSLATION']); R = acc(ext['attributes']['ROTATION']) if 'ROTATION' in ext['attributes'] else None
    S = acc(ext['attributes']['SCALE']) if 'SCALE' in ext['attributes'] else None
    L = []
    for i, (x, y, z) in enumerate(T):
        if abs(x) > 258 or abs(z) > 258 or (abs(x) > 86 and abs(z) > 86): continue
        q = R[i].tolist() if R is not None else [0, 0, 0, 1]
        yaw = float(np.degrees(2 * np.arctan2(q[1], q[3])))          # Rotation um Y (Spiel)
        s = S[i].tolist() if S is not None else [1, 1, 1]
        L.append([round(float(x), 3), round(float(y), 3), round(float(z), 3), round(yaw, 2), [round(v, 3) for v in s]])
    out[nm] = L
json.dump(out, open(sys.argv[1], 'w'), indent=0)
print({k: len(v) for k, v in out.items()})

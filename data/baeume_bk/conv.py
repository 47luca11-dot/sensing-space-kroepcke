import numpy as np, sys
from PIL import Image
for n, q in (('farbe', 90), ('normal', 92)):
    a = np.load(sys.argv[1] + '/imp_' + n + '.npy').astype(np.float32)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(sys.argv[2] + '/impostor_' + n + '.webp', quality=q, method=6, exact=True)

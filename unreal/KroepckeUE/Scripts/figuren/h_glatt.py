# Höhenkarte (Splat-Tiefe) glätten: gewichtete Gauß-Faltung nur über belegte Texel, schwache Deckung -> neutral
# Aufruf: python h_glatt.py <k8> <id> [sigma=3]
import sys, numpy as np
from PIL import Image
from scipy import ndimage
K8, ID = sys.argv[1], sys.argv[2]; SIG = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
Image.MAX_IMAGE_PIXELS = None
h = np.asarray(Image.open(K8 + "/%s_hoehe.png" % ID)).astype(np.float32) / 65535 - 0.5
dk = np.asarray(Image.open(K8 + "/%s_deckung.png" % ID)).astype(np.float32) / 255
w = np.clip((dk - 0.3) / 0.5, 0, 1)
hs = ndimage.gaussian_filter(h * w, SIG); ws = ndimage.gaussian_filter(w, SIG)
erg = hs / np.maximum(ws, 1e-3) * np.clip(ws * 2, 0, 1)
# grobe Formanteile entfernen (die stecken schon in der Hülle): Hochpass mit 12*sigma
erg = erg - ndimage.gaussian_filter(erg, SIG * 12)
erg = np.clip(erg, -0.5, 0.5)
Image.fromarray(((erg + 0.5) * 65535).astype(np.uint16)).save(K8 + "/%s_hoehe_glatt.png" % ID)
print(ID, "Höhe geglättet, Std %.4f" % erg.std())

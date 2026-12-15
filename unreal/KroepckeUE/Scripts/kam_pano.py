# Kamera an Street-View-Position: python kam_pano.py NAME lat lon heading [pitch] -> _k.py (Spiel: x Ost, z Sued, y oben)
import sys, math, os
from pyproj import Transformer
E0, N0 = 550298.88274216, 5802940.705715501
args = sys.argv[1:]; K = {}
while args:
  name, la, lo, hd = args[0], float(args[1]), float(args[2]), float(args[3]); args = args[4:]; pt = 0
  E, N = Transformer.from_crs(4326, 25832, always_xy=True).transform(lo, la)
  x, z = E - E0, -(N - N0); y = 2.4                      # Street-View-Kamerahoehe ~2,4 m
  dx, dz = math.sin(math.radians(hd)), -math.cos(math.radians(hd))
  t = (x + dx * 20, y + 20 * math.tan(math.radians(pt)), z + dz * 20)
  K[name] = ((x, y, z), t); print(name, round(x, 1), round(z, 1))
H = os.path.dirname(os.path.abspath(__file__))
open(os.path.join(H, '_k.py'), 'w').write('KAMS = %r\n' % K + open(os.path.join(H, 'kam_set.py')).read())

# Inter (SIL Open Font License 1.1, liegt Blender bei) -> vier statische TTF-Schnitte für das Glas-UI (Ziffern sind darin gleich breit)
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset
import os
Q = r"C:\Program Files\Blender Foundation\Blender 5.3\5.3\datafiles\fonts\Inter.woff2"
Z = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schrift")
for name, opsz, wght in (("GlasText", 14, 500), ("GlasTextFett", 14, 620), ("GlasTitel", 28, 650), ("GlasZahl", 32, 560)):
    f = TTFont(Q); f.flavor = None
    f = instantiateVariableFont(f, {"opsz": opsz, "wght": wght})
    o = subset.Options(); o.layout_features = ["kern", "mark", "ccmp"]; o.name_IDs = ["*"]; o.notdef_outline = True
    s = subset.Subsetter(o); s.populate(unicodes=list(range(0x20, 0x250)) + list(range(0x2000, 0x2070)) + [0x20AC, 0x2122, 0x2190, 0x2191, 0x2192, 0x2193, 0x2212, 0x00D7])
    s.subset(f)
    for i in (1, 4, 6, 16): f["name"].setName("Inter " + name if i != 6 else "Inter-" + name, i, 3, 1, 0x409)
    p = os.path.join(Z, name + ".ttf"); f.save(p); print(name, os.path.getsize(p) // 1024, "KB")

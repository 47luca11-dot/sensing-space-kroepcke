# Schreibt data/photogrammetrie/ernst_august/quellen.json für die verwendeten Fotos (fotos/: ov_<id8>.jpg aus Openverse + Nutzerfoto).
import json, os, sys
ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
D = os.path.join(ROOT, "data", "photogrammetrie", "ernst_august")
R = json.load(open(os.path.join(D, "kandidaten_openverse.json"), encoding="utf-8"))
by8 = {k[:8]: v for k, v in R.items()}
Q = []
for f in sorted(os.listdir(os.path.join(D, "fotos"))):
    if f.startswith("ov_"):
        r = by8[f[3:11]]
        Q.append(dict(datei=f, titel=r.get("title"), seite=r.get("foreign_landing_url"), bild_url=r.get("url"), urheber=r.get("creator"),
                      lizenz=f"CC {r.get('license','').upper()} {r.get('license_version','')}".strip(), lizenz_url=r.get("license_url"), quelle=r.get("source")))
    else:
        Q.append(dict(datei=f, titel="Referenzfoto des Nutzers (Wikimedia-Commons-Qualität)", seite=None, urheber="unbekannt", lizenz="unbekannt"))
json.dump(dict(beschreibung="Fotos für die Photogrammetrie des Ernst-August-Denkmals; bleiben lokal (data/photogrammetrie/ ist in .gitignore). "
               "Wikimedia Commons lieferte am 2026-11-23 durchgehend HTTP 429 -> keine Commons-Fotos; Kandidatenliste in kandidaten.json.", fotos=Q),
          open(os.path.join(D, "quellen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sys.stdout.reconfigure(encoding="utf-8")
from collections import Counter
print(len(Q), Counter(q["lizenz"] for q in Q))

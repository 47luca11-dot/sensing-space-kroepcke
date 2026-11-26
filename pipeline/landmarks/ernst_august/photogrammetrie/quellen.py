# Schreibt data/photogrammetrie/ernst_august/quellen.json (Lizenz/Urheber je verwendetem Foto) und gibt einen Markdown-Block
# für web/assets/city/landmarks/ATTRIBUTION.md aus. Verwendete Fotos = Dateien in fotos/ (Name = <index>.jpg aus kandidaten.json).
import json, os, re, sys, html
ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
D = os.path.join(ROOT, "data", "photogrammetrie", "ernst_august")
K = json.load(open(os.path.join(D, "kandidaten.json"), encoding="utf-8"))["files"]
def plain(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()
used = sorted(int(f[:4]) for f in os.listdir(os.path.join(D, "fotos")) if f.endswith(".jpg"))
Q = []
for i in used:
    f = K[i]
    Q.append(dict(datei=f"{i:04d}.jpg", titel=f["title"], seite=f["page"], urheber=plain(f["artist"]) or plain(f["credit"]),
                  lizenz=f["license"], lizenz_url=f["license_url"], datum=plain(f["date"])[:40], original_px=[f["w"], f["h"]]))
json.dump(dict(beschreibung="Fotos für die Photogrammetrie des Ernst-August-Denkmals (Wikimedia Commons), heruntergeladen als 1920-px-Vorschau",
               fotos=Q), open(os.path.join(D, "quellen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sys.stdout.reconfigure(encoding="utf-8")
for q in Q: print(f"  - \"{q['titel'][5:]}\" – {q['urheber']} – {q['lizenz']} – {q['seite']}")
print(len(Q), "Fotos", file=sys.stderr)

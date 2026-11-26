# Lädt Kandidatenfotos (1920 px breite Commons-Vorschau bzw. Original, wenn kleiner) in einen Rohordner (untrusted data, wird nur als Bild gelesen).
# Aufruf: python -I download.py <rohordner> [indexliste.txt]   – respektiert Retry-After, langsames Tempo.
import json, os, sys, time, re, urllib.request, urllib.error
ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
K = json.load(open(os.path.join(ROOT, "data", "photogrammetrie", "ernst_august", "kandidaten.json"), encoding="utf-8"))
RAW = sys.argv[1]; os.makedirs(RAW, exist_ok=True)
UA = "hannover-game-photogrammetry/1.0 (non-commercial 3D reconstruction of a public monument)"
SKIP = re.compile(r"Göttinger Sieben|Goettingen|Göttingen|Album|Marienburg|Stadtmodell|Medaille|Zeichnung|Illustrirte|Holzstich|Ansichtskarten|PC 0|CDV|Möbus|tram|Solaris|Linie GVH|Kiosk|Киоск|Post Office|Coffee|Galeria|Brunnen|Polizeipferde|Hundestaffel|Sprengel|Asphalt|Kaufhof", re.I)
if len(sys.argv) > 2: idx = [int(x) for x in open(sys.argv[2]).read().split()]
else:
    idx = []
    for i, f in enumerate(K["files"]):
        if "jpeg" not in (f.get("mime") or "") or not f.get("url") or SKIP.search(f["title"]): continue
        m = re.search(r"(1[5-9]\d\d|20\d\d)", f.get("date") or "")
        if m and int(m.group(1)) < 1960: continue
        idx.append(i)
print(len(idx), "Dateien", flush=True)
def get(u, p):
    for k in range(40):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=120) as r: data = r.read()
            open(p, "wb").write(data); return True
        except urllib.error.HTTPError as e:
            ra = int(e.headers.get("Retry-After") or 30) if e.code == 429 else 10
            print("  HTTP", e.code, "warte", ra, flush=True); time.sleep(max(ra, 600))
        except Exception as e: print("  Fehler", e, flush=True); time.sleep(15)
    return False
for n, i in enumerate(idx):
    f = K["files"][i]; p = os.path.join(RAW, f"{i:04d}.jpg")
    if os.path.exists(p) and os.path.getsize(p) > 1000: continue
    u = f["url"] if (f.get("w") or 0) <= 1920 else re.sub(r"/\d+px-", "/1920px-", f["thumb"])
    ok = get(u, p); print(n, i, "ok" if ok else "FEHLT", f["title"][5:70], flush=True)
    time.sleep(60.0)
print("fertig", flush=True)

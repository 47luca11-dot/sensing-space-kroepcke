# Sammelt Fotos des Ernst-August-Denkmals über die Openverse-API (Flickr u. a., ohne Schlüssel) und lädt die Nicht-Wikimedia-Bilder.
# Aufruf: python -I openverse.py <rohordner>   -> data/photogrammetrie/ernst_august/kandidaten_openverse.json, Bilder ov_<n>.jpg
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
D = os.path.join(ROOT, "data", "photogrammetrie", "ernst_august"); RAW = sys.argv[1]; os.makedirs(RAW, exist_ok=True)
UA = "hannover-game-photogrammetry/1.0 (non-commercial 3D reconstruction of a public monument)"
QS = ["Hannover Hauptbahnhof", "Hannover Hbf", "Hanover main station", "Hannover Bahnhof", "Hanover Germany statue", "Hannover Reiterstatue", "Hannover Denkmal Pferd", "Hannover horse statue", "Hanover Germany horse", "Ernst August König Hannover", "Ernst-August Hannover Denkmal Bahnhof", "Hannover station square", "Ernst-August-Denkmal Hannover", "Ernst August Denkmal", "Ernst August statue Hannover", "Ernst August Hannover", "Ernst-August-Platz Hannover",
      "Reiterstandbild Hauptbahnhof Hannover", "Reiterdenkmal Hannover", "Hannover Hauptbahnhof statue", "Hanover station statue", "Hannover Hbf Denkmal",
      "Ernest Augustus statue Hanover", "Ernst August Reiter Hannover", "unterm Schwanz Hannover", "Hannover equestrian statue", "Hannover Hauptbahnhof Reiter"]
def get(u, binary=False):
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=90) as r:
                return r.read() if binary else json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410, 403): return None
            ra = int(e.headers.get("Retry-After") or 20); print(" HTTP", e.code, "warte", ra, flush=True); time.sleep(ra + 2)
        except Exception as e: print(" Fehler", e, flush=True); time.sleep(10)
    return None
P = os.path.join(D, "kandidaten_openverse.json")
R = json.load(open(P, encoding="utf-8")) if os.path.exists(P) else {}
for q in QS:
    for page in range(1, 6):
        d = get("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(dict(q=q, page_size=20, page=page)))
        if not d: break
        for r in d["results"]: R.setdefault(r["id"], dict(r, query=q))
        print(q, page, len(R), flush=True)
        if page >= d.get("page_count", 1): break
        time.sleep(1.5)
json.dump(R, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ids = sorted(R)
for n, i in enumerate(ids):
    r = R[i]
    if r.get("source") == "wikimedia" or r.get("provider") == "wikimedia": continue
    p = os.path.join(RAW, f"ov_{i[:8]}.jpg")
    if os.path.exists(p): continue
    b = get(r["url"], binary=True)
    if b and len(b) > 5000: open(p, "wb").write(b); print(n, "ok", r["source"], r["title"][:60], flush=True)
    else: print(n, "FEHLT", r["url"], flush=True)
    time.sleep(1.5)
print("fertig", flush=True)

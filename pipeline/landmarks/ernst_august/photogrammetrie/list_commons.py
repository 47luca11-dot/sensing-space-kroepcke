# Listet alle Dateien der Commons-Kategorie "Ernst-August-Denkmal (Hannover)" inkl. Unterkategorien (rekursiv) mit Metadaten.
# Ausgabe: data/photogrammetrie/ernst_august/kandidaten.json
import json, os, sys, time, urllib.request, urllib.parse
ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
OUT = os.path.join(ROOT, "data", "photogrammetrie", "ernst_august")
UA = "hannover-game-photogrammetry/1.0"
API = "https://commons.wikimedia.org/w/api.php"

def q(**p):
    p.update(format="json", formatversion=2)
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(p), headers={"User-Agent": UA})
    for i in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
        except Exception as e:
            print("retry", e); time.sleep(3 * (i + 1))
    raise RuntimeError("API")

def members(cat, typ):
    out, cont = [], {}
    while True:
        d = q(action="query", list="categorymembers", cmtitle=cat, cmtype=typ, cmlimit=500, **cont)
        out += d["query"]["categorymembers"]
        if "continue" not in d: return out
        cont = {"cmcontinue": d["continue"]["cmcontinue"]}; time.sleep(0.5)

def main():
    start = sys.argv[1:] or ["Category:Ernst-August-Denkmal (Hannover)"]
    seen, todo, files = set(), list(start), {}
    while todo:
        c = todo.pop()
        if c in seen: continue
        seen.add(c); print("Kategorie", c)
        for m in members(c, "file"): files.setdefault(m["title"], []).append(c)
        for s in members(c, "subcat"): todo.append(s["title"])
        time.sleep(0.5)
    titles = sorted(files); info = {}
    for i in range(0, len(titles), 40):
        d = q(action="query", titles="|".join(titles[i:i + 40]), prop="imageinfo", iiprop="url|extmetadata|size|mime", iiurlwidth=2400)
        for p in d["query"]["pages"]:
            ii = (p.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {})
            g = lambda k: (em.get(k) or {}).get("value", "")
            info[p["title"]] = dict(title=p["title"], cats=files.get(p["title"], []), w=ii.get("width"), h=ii.get("height"), mime=ii.get("mime"),
                                    url=ii.get("url"), thumb=ii.get("thumburl"), page=ii.get("descriptionurl"),
                                    artist=g("Artist"), license=g("LicenseShortName"), license_url=g("LicenseUrl"), credit=g("Credit"),
                                    date=g("DateTimeOriginal"), desc=g("ImageDescription")[:300])
        time.sleep(0.5)
    os.makedirs(OUT, exist_ok=True)
    json.dump(dict(categories=sorted(seen), files=list(info.values())), open(os.path.join(OUT, "kandidaten.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(seen), "Kategorien,", len(info), "Dateien")
main()

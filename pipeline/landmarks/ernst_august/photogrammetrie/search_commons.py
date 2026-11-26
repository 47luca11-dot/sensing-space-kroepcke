# Ergänzt kandidaten.json um Treffer aus Commons-Volltextsuche (Dateinamensraum) und weiteren Kategorien (nicht rekursiv).
import json, os, sys, time, urllib.request, urllib.parse
ROOT = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover"
OUT = os.path.join(ROOT, "data", "photogrammetrie", "ernst_august")
UA = "hannover-game-photogrammetry/1.0"; API = "https://commons.wikimedia.org/w/api.php"
QUERIES = ['"Ernst-August-Denkmal"', '"Ernst August Denkmal" Hannover', 'Ernst-August Reiterdenkmal Hannover', 'Ernst-August-Platz Hannover Denkmal',
           'Hannover Hauptbahnhof Ernst August statue', 'Ernst Augustus statue Hanover', '"unterm Schwanz" Hannover', 'Hannover Reiterstandbild Bahnhof',
           'Ernst-August-Statue Hannover', 'Hannover Ernst August Reiter']
CATS = ["Category:Ernst-August-Platz (Hannover)"]
def q(**p):
    p.update(format="json", formatversion=2)
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(p), headers={"User-Agent": UA})
    for i in range(8):
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
        except Exception as e: print("retry", e); time.sleep(20 * (i + 1))
    raise RuntimeError
def main():
    K = json.load(open(os.path.join(OUT, "kandidaten.json"), encoding="utf-8"))
    have = {f["title"] for f in K["files"]}; new = {}
    for s in QUERIES:
        off = 0
        while off is not None and off < 1000:
            d = q(action="query", list="search", srsearch=s, srnamespace=6, srlimit=100, sroffset=off)
            for h in d["query"]["search"]:
                if h["title"] not in have: new.setdefault(h["title"], []).append("search:" + s)
            off = d.get("continue", {}).get("sroffset"); time.sleep(2.0)
    for c in CATS:
        cont = {}
        while True:
            d = q(action="query", list="categorymembers", cmtitle=c, cmtype="file", cmlimit=500, **cont)
            for m in d["query"]["categorymembers"]:
                if m["title"] not in have: new.setdefault(m["title"], []).append(c)
            if "continue" not in d: break
            cont = {"cmcontinue": d["continue"]["cmcontinue"]}; time.sleep(2.0)
    titles = sorted(new); print(len(titles), "neue Titel")
    for i in range(0, len(titles), 40):
        d = q(action="query", titles="|".join(titles[i:i + 40]), prop="imageinfo", iiprop="url|extmetadata|size|mime", iiurlwidth=2400)
        for p in d["query"]["pages"]:
            ii = (p.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {}); g = lambda k: (em.get(k) or {}).get("value", "")
            K["files"].append(dict(title=p["title"], cats=new.get(p["title"], []), w=ii.get("width"), h=ii.get("height"), mime=ii.get("mime"),
                url=ii.get("url"), thumb=ii.get("thumburl"), page=ii.get("descriptionurl"), artist=g("Artist"), license=g("LicenseShortName"),
                license_url=g("LicenseUrl"), credit=g("Credit"), date=g("DateTimeOriginal"), desc=g("ImageDescription")[:300]))
        time.sleep(2.0)
    json.dump(K, open(os.path.join(OUT, "kandidaten.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(K["files"]), "Kandidaten gesamt")
main()

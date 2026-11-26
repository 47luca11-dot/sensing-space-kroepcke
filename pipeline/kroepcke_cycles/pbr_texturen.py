"""Hochrealistische PBR-Texturen (Poly Haven + ambientCG, beide CC0) für Atmosphäre-Modus und Blender-Bake-Szenen.

Lädt die Sets aus SETS über die Poly-Haven-API (api.polyhaven.com) bzw. aus ACG über die ambientCG-API
(ambientcg.com/api/v2/full_json + ambientcg.com/get?file=<id>_<k>K-JPG.zip) und packt sie fürs Spiel:
  web/assets/textures/polyhaven/<id>/<id>_diff_<k>k.webp  Albedo (sRGB), Ambient Occlusion leicht eingerechnet (AO^0,5)
  web/assets/textures/polyhaven/<id>/<id>_nr_<k>k.jpg     R,G = Normal X/Y (OpenGL, +Y oben), B = Rauheit (linear), JPEG 4:4:4
  web/assets/textures/polyhaven/<id>/pbr.json            Herkunft/Lizenz, reale Kachelgröße, mittlere lineare Albedo (Normierung)
Rohdateien (Poly-Haven-JPGs bzw. die benötigten JPGs aus dem ambientCG-ZIP) landen in data/polyhaven_raw/tex/<id>/ (git-ignoriert, jederzeit neu ladbar).
Außerdem wird pipeline/kroepcke_cycles/materialien.json (Zuordnung Material -> Set) nach
web/assets/textures/polyhaven/materialien.json kopiert (der Dev-Server liefert nur web/ aus).

Aufruf (Repo-Wurzel output/hannover):
  uv run --no-project --python 3.11 --with numpy,pillow python pipeline/kroepcke_cycles/pbr_texturen.py [--nur id,id] [--neu] [--sync]
  --sync: nur materialien.json kopieren
  --nur akzeptiert Poly-Haven-IDs (SETS) und ambientCG-IDs (ACG)
"""
import argparse, json, os, shutil, sys, urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[2]
WEB_TEX = ROOT / 'web' / 'assets' / 'textures' / 'polyhaven'
RAW = ROOT / 'data' / 'polyhaven_raw' / 'tex'
UA = {'User-Agent': 'sensing-space-texture-fetch/1.0'}

# id -> (Auflösungen in k, Verwendung)
SETS = {
    'granite_tile':          ([1, 2, 4], 'Kröpcke-Platz: graue Granit-Großplatten'),
    'concrete_pavement_02':  ([1, 2], 'Fußgängerzone/Gehweg: helle Betonplatten'),
    'pavement_04':           ([1, 2], 'Gehweg: Betonsteinpflaster im Läuferverband'),
    'brick_pavement_02':     ([1, 2], 'Kröpcke/Fußgängerzone: hellgraues Betonsteinpflaster im Läuferverband (nach Street View 2026-11-25)'),
    'cobblestone_floor_03':  ([1, 2], 'Kleinpflaster / Großpflaster (Fahrbahn, Rinne)'),
    'patterned_cobblestone': ([1], 'Segmentbogenpflaster'),
    'asphalt_02':            ([1, 2], 'Fahrbahn-Asphalt (dunkel)'),
    'asphalt_04':            ([1], 'Asphalt hell/verwittert (Rad-/Nebenwege)'),
    'granite_tile_03':       ([1, 2], 'Bordstein, Granitstufen, Naturstein-Sockel'),
    'gravel_floor_02':       ([1], 'Kies (Wege, Kiesdächer, Gleisschotter)'),
    'concrete_wall_008':     ([1, 2], 'Beton / Betonfertigteile / Paneele'),
    'plastered_wall_04':     ([1, 2], 'Putzfassaden (eingefärbt mit der Stadtmodell-Farbe)'),
    'plastered_wall':        ([1], 'Gesimse/Fensterfaschen (trim), feiner Putz'),
    'plaster_grey_04':       ([1, 2], 'Putzfassaden mit Flecken/Verwitterung (v2)'),
    'concrete_wall_007':     ([1, 2], 'Sichtbeton/Paneele mit Schalungsfugen und Flecken (v2)'),
    'red_brick':             ([1, 2], 'Klinker/Ziegel der Gründerzeit-Fassaden'),
    'yellow_brick':          ([1], 'gelber Verblendziegel'),
    'sandstone_blocks_08':   ([1, 2], 'Sandstein-/Werksteinfassaden'),
    'clay_roof_tiles_02':    ([1, 2], 'Dachziegel'),
    'roof_slates_02':        ([1], 'Schieferdächer'),
    'bitumen':               ([1], 'Flachdach-Bitumenbahn'),
    'metal_plate_02':        ([1], 'Metall (Zink-/Blechdach-Detail, Stadtmöbel)'),
    'weathered_planks':      ([1], 'Holz (Bänke, Kübel)'),
}

# ambientCG (CC0): id -> (Auflösungen in k, Verwendung, reale Kachelgröße in m falls die API keine nennt)
ACG = {
    'SurfaceImperfections008': ([1], 'Glas: Schlieren/Wischspuren in Rauheit und Normale (Schaufenster, Fenster, Vordächer)', 1.5),
    'Metal027':                ([1], 'pulverbeschichtetes/lackiertes Metall: Fensterrahmen, Türen, Brüstungspaneele, Portale', 1.0),
    'Metal009':                ([1], 'gebürsteter Edelstahl/Aluminium: Edelstahl-Stadtmöbel, eloxierte Bronze-Paneele', 1.0),
    'Metal015':                ([1], 'Kupfer-/Bronze-Patina: Kupferdächer (Café Kröpcke, Marktkirche), Bronze', 1.5),
    'Fabric061':               ([1], 'Markisenstoff/Textil (Acryl-Markisen, Stoffbahnen)', 0.4),
    'Tiles139':                ([1, 2], 'Kalkstein (Jura, geschliffen) in Platten: Kröpcke-Center/P&C', 2.0),
}


def get(url, dst=None):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    if dst:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
    return data


def srgb2lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin2srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def load(p, mode):
    return np.asarray(Image.open(p).convert(mode), dtype=np.float32) / 255.0


def process(sid, res, info, neu=False):
    files = json.loads(get(f'https://api.polyhaven.com/files/{sid}'))
    top = f'{max(res)}k'
    raw = {}
    for key, short in (('Diffuse', 'diff'), ('nor_gl', 'nor_gl'), ('Rough', 'rough'), ('AO', 'ao'), ('arm', 'arm')):
        if key not in files or top not in files[key]:
            continue
        u = files[key][top]['jpg']['url']
        dst = RAW / sid / os.path.basename(u)
        if not dst.exists() or neu:
            print('  lade', os.path.basename(u)); get(u, dst)
        raw[short] = dst
    out = WEB_TEX / sid
    out.mkdir(parents=True, exist_ok=True)
    diff = load(raw['diff'], 'RGB')
    lin = srgb2lin(diff)
    ao = None
    if 'ao' in raw:
        ao = load(raw['ao'], 'L')
    elif 'arm' in raw:
        ao = load(raw['arm'], 'RGB')[..., 0]
    if ao is not None:
        lin = lin * np.power(np.clip(ao, 0.05, 1.0), 0.5)[..., None]
    rough = load(raw['rough'], 'L') if 'rough' in raw else load(raw['arm'], 'RGB')[..., 1]
    nrm = load(raw['nor_gl'], 'RGB')
    dimg = Image.fromarray((lin2srgb(lin) * 255 + 0.5).astype(np.uint8), 'RGB')
    nr = np.dstack([nrm[..., 0], nrm[..., 1], rough])
    nimg = Image.fromarray((nr * 255 + 0.5).astype(np.uint8), 'RGB')
    for k in res:
        s = k * 1024
        d = dimg if dimg.width == s else dimg.resize((s, s), Image.LANCZOS)
        n = nimg if nimg.width == s else nimg.resize((s, s), Image.LANCZOS)
        d.save(out / f'{sid}_diff_{k}k.webp', 'WEBP', quality=88, method=6)
        n.save(out / f'{sid}_nr_{k}k.jpg', 'JPEG', quality=93, subsampling=0)
    small = np.asarray(dimg.resize((256, 256), Image.BOX), dtype=np.float32) / 255.0
    mean = srgb2lin(small).reshape(-1, 3).mean(0)
    meta = json.loads(get(f'https://api.polyhaven.com/info/{sid}'))
    dims = meta.get('dimensions') or [2000, 2000]
    pj = {
        'id': sid, 'name': meta.get('name', sid), 'autor': ', '.join(meta.get('authors', {}).keys()),
        'lizenz': 'CC0 1.0 (Public Domain)', 'quelle': f'https://polyhaven.com/a/{sid}',
        'geladen': '2026-11-24', 'groesse_m': [round(dims[0] / 1000, 3), round(dims[1] / 1000, 3)],
        'albedo_mittel': [round(float(v), 4) for v in mean], 'rauheit_mittel': round(float(rough.mean()), 3),
        'aufloesungen_k': res, 'verwendung': info,
        'dateien': {'diff': sid + '_diff_{k}k.webp', 'nr': sid + '_nr_{k}k.jpg'},
        'kodierung': 'diff: sRGB-Albedo inkl. AO^0.5; nr: R,G = Normal-XY (OpenGL, 0.5 = flach), B = Rauheit (linear)',
    }
    (out / 'pbr.json').write_text(json.dumps(pj, indent=1, ensure_ascii=False), encoding='utf-8')
    print(f'  {sid}: Albedo-Mittel {pj["albedo_mittel"]}, Rauheit {pj["rauheit_mittel"]}, {pj["groesse_m"]} m')


def process_acg(sid, res, info, size_m, neu=False):
    """ambientCG: ZIP je Auflösung laden, Color/NormalGL/Roughness/AO herausziehen, gleiches Ausgabeformat wie Poly Haven."""
    import zipfile, io
    meta = json.loads(get(f'https://ambientcg.com/api/v2/full_json?id={sid}&include=dimensionsData,displayData'))['foundAssets'][0]
    top = max(res)
    rdir = RAW / sid
    want = {'Color': 'diff', 'NormalGL': 'nor_gl', 'Roughness': 'rough', 'AmbientOcclusion': 'ao'}
    raw = {short: rdir / f'{sid}_{top}K-JPG_{key}.jpg' for key, short in want.items()}
    if neu or not raw['nor_gl'].exists():
        zf = f'{sid}_{top}K-JPG.zip'
        print('  lade', zf)
        z = zipfile.ZipFile(io.BytesIO(get(f'https://ambientcg.com/get?file={zf}')))
        rdir.mkdir(parents=True, exist_ok=True)
        for n in z.namelist():   # nur die bekannten Karten, Namen selbst gebildet (kein Pfad aus dem Archiv)
            for key, short in want.items():
                if n == f'{sid}_{top}K-JPG_{key}.jpg':
                    raw[short].write_bytes(z.read(n))
    nrm = load(raw['nor_gl'], 'RGB')
    S = nrm.shape[0]
    diff = load(raw['diff'], 'RGB') if raw['diff'].exists() else np.full((S, S, 3), 0.5, np.float32)
    # Sets ohne Roughness-Karte (SurfaceImperfections*: die Color-Karte IST die Imperfektions-/Rauheitsmaske) -> Rauheit aus der Luminanz
    rough = load(raw['rough'], 'L') if raw['rough'].exists() else (diff @ np.array([0.2126, 0.7152, 0.0722], np.float32))
    lin = srgb2lin(diff)
    if raw['ao'].exists():
        lin = lin * np.power(np.clip(load(raw['ao'], 'L'), 0.05, 1.0), 0.5)[..., None]
    out = WEB_TEX / sid
    out.mkdir(parents=True, exist_ok=True)
    dimg = Image.fromarray((lin2srgb(lin) * 255 + 0.5).astype(np.uint8), 'RGB')
    nimg = Image.fromarray((np.dstack([nrm[..., 0], nrm[..., 1], rough]) * 255 + 0.5).astype(np.uint8), 'RGB')
    for k in res:
        s = k * 1024
        d = dimg if dimg.width == s else dimg.resize((s, s), Image.LANCZOS)
        n = nimg if nimg.width == s else nimg.resize((s, s), Image.LANCZOS)
        d.save(out / f'{sid}_diff_{k}k.webp', 'WEBP', quality=88, method=6)
        n.save(out / f'{sid}_nr_{k}k.jpg', 'JPEG', quality=93, subsampling=0)
    small = np.asarray(dimg.resize((256, 256), Image.BOX), dtype=np.float32) / 255.0
    mean = srgb2lin(small).reshape(-1, 3).mean(0)
    dx = (meta.get('dimensionX') or 0) / 100.0
    g = round(dx, 3) if dx > 0 else size_m
    pj = {
        'id': sid, 'name': meta.get('displayName', sid), 'autor': 'ambientCG (Lennart Demes)',
        'lizenz': 'CC0 1.0 (Public Domain)', 'quelle': f'https://ambientcg.com/a/{sid}',
        'geladen': '2026-11-26', 'groesse_m': [g, g],
        'albedo_mittel': [round(float(v), 4) for v in mean], 'rauheit_mittel': round(float(rough.mean()), 3),
        'aufloesungen_k': res, 'verwendung': info,
        'dateien': {'diff': sid + '_diff_{k}k.webp', 'nr': sid + '_nr_{k}k.jpg'},
        'kodierung': 'diff: sRGB-Albedo inkl. AO^0.5; nr: R,G = Normal-XY (OpenGL, 0.5 = flach), B = Rauheit (linear)',
    }
    (out / 'pbr.json').write_text(json.dumps(pj, indent=1, ensure_ascii=False), encoding='utf-8')
    print(f'  {sid}: Albedo-Mittel {pj["albedo_mittel"]}, Rauheit {pj["rauheit_mittel"]}, {pj["groesse_m"]} m')


def sync():
    src = Path(__file__).with_name('materialien.json')
    if src.exists():
        shutil.copyfile(src, WEB_TEX / 'materialien.json')
        print('materialien.json ->', WEB_TEX / 'materialien.json')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--nur', default='')
    ap.add_argument('--neu', action='store_true')
    ap.add_argument('--sync', action='store_true')
    a = ap.parse_args()
    if not a.sync:
        ids = [s for s in a.nur.split(',') if s] or list(SETS) + list(ACG)
        for sid in ids:
            print(sid)
            try:
                if sid in ACG:
                    process_acg(sid, *ACG[sid], neu=a.neu)
                else:
                    process(sid, SETS[sid][0], SETS[sid][1], a.neu)
            except Exception as e:  # ein fehlendes Set soll die anderen nicht aufhalten
                print('  FEHLER', sid, e, file=sys.stderr)
    sync()

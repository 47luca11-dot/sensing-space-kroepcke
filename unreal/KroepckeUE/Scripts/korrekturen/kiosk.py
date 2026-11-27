# Kiosk Staendehausstrasse / Karmarschstrasse (Google-Maps-Foto + Street View Aug. 2022, Pano oMJSIWEAp55fccTMJR0FIQ, Blick 218 Grad)
#   blender -b --factory-startup -P kiosk.py -- gebaeude.json <out_dir>
# Klassischer Zeitungskiosk: Metallrahmen hellgrau, unten dunkle Paneele mit Werbung, rundum Vitrinen mit
# Zeitschriften, Verkaufsklappe mit Ablage, umlaufender Leuchtkasten (vorn "KIOSK" rot auf gelb), Flachdach mit Ueberstand.
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'fassaden.py'), encoding='utf-8').read().split('def main():')[0]
exec(src)

KX, KZ = -79.8, 168.2          # Mitte (Spielframe)
ROT = (0.61, -0.79)            # Vorderseite schaut Richtung Nordost (zum Platz der Weltausstellung / Kroepcke)
B, T, H = 2.9, 2.2, 2.62        # Breite, Tiefe, Hoehe bis Dachunterkante
Y0 = -0.63            # Pflasterhoehe an der Stelle (Raycast Kachel k_0_172)

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    std_mats()
    mat('Kiosk_Rahmen', (0.72, 0.73, 0.74), rough=0.35, metal=0.8)
    mat('Kiosk_Paneel', (0.14, 0.15, 0.16), rough=0.45, metal=0.4)
    mat('Kiosk_Dach', (0.80, 0.80, 0.79), rough=0.5, metal=0.5)
    mat('Kiosk_Leucht_Gelb', (1.0, 0.62, 0.02), rough=0.4, emit=(1.0, 0.55, 0.02), estr=0.9)
    mat('Kiosk_Leucht_Weiss', (0.95, 0.95, 0.95), rough=0.4, emit=(1.0, 1.0, 1.0), estr=1.8)
    mat('Werbung_Edeka_Gelb', (0.98, 0.84, 0.0), rough=0.5)
    mat('Werbung_Edeka_Blau', (0.0, 0.25, 0.60), rough=0.5)
    mat('Werbung_Schwarz', (0.04, 0.04, 0.05), rough=0.5)
    for i, c in enumerate([(0.85, 0.15, 0.1), (0.1, 0.3, 0.7), (0.95, 0.85, 0.2), (0.9, 0.9, 0.9), (0.2, 0.6, 0.3), (0.85, 0.4, 0.6)]):
        mat(f'Zeitschrift_{i}', c, rough=0.3)
    M = Mesh(); rnd = random.Random(7)
    n = Vector((ROT[0], -ROT[1], 0)).normalized(); t = Vector((-n.y, n.x, 0))
    c = Vector((KX, -KZ, 0))
    # Ecken (Blender): vorn links/rechts, hinten
    corners = [c - t * B / 2 + n * T / 2, c + t * B / 2 + n * T / 2, c + t * B / 2 - n * T / 2, c - t * B / 2 - n * T / 2]
    seiten = []
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        d = (b - a); L = d.length; tt = d.normalized(); nn = Vector((tt.y, -tt.x, 0))
        seiten.append(Frame(a, b, nn))
    namen = ['vorn', 'rechts', 'hinten', 'links']
    for k, F in enumerate(seiten):
        L = F.L; nm = namen[k]
        # Sockel + Paneele unten
        fbox(M, F, 0, L, Y0 - 0.2, Y0 + 0.1, -0.03, 0.02, 'granite_polished')
        fquad(M, F, 0, L, Y0 + 0.1, Y0 + 1.0, 0, 'Kiosk_Paneel')
        # Werbeflaechen
        if nm in ('rechts', 'links'):
            fbox(M, F, 0.15, L - 0.15, Y0 + 0.2, Y0 + 0.95, 0, 0.015, 'Werbung_Edeka_Gelb' if nm == 'rechts' else 'Werbung_Schwarz')
        # Vitrinen 1.0 - 2.15
        v0, v1 = Y0 + 1.0, Y0 + 2.15
        if nm == 'vorn':
            # Verkaufsklappe mittig
            k0, k1 = L / 2 - 0.5, L / 2 + 0.5
            for (a0, a1) in [(0.05, k0 - 0.05), (k1 + 0.05, L - 0.05)]:
                fquad(M, F, a0, a1, v0, v1, -0.05, 'Glas_Schaufenster')
                rahmen(M, F, a0, a1, v0, v1, -0.02, 'Kiosk_Rahmen', w=0.04, t=0.05, teil_v=[(v0 + v1) / 2])
                for r in range(3):                       # Zeitschriften dahinter
                    for s in range(int((a1 - a0) / 0.24)):
                        u = a0 + 0.03 + s * 0.24
                        fbox(M, F, u, u + 0.21, v0 + 0.05 + r * 0.37, v0 + 0.33 + r * 0.37, -0.16, -0.12, f'Zeitschrift_{rnd.randrange(6)}')
            fquad(M, F, k0 - 0.05, k0, v0, v1, 0, 'Kiosk_Rahmen'); fquad(M, F, k1, k1 + 0.05, v0, v1, 0, 'Kiosk_Rahmen')
            laibung(M, F, k0, k1, v0 + 0.1, v1 - 0.1, 0.3, 'Kiosk_Paneel', unten=False)
            fquad(M, F, k0, k1, v0, v0 + 0.1, 0, 'Kiosk_Paneel'); fquad(M, F, k0, k1, v1 - 0.1, v1, 0, 'Kiosk_Paneel')
            fbox(M, F, k0 - 0.05, k1 + 0.05, v0 + 0.06, v0 + 0.1, -0.3, 0.28, 'Kiosk_Rahmen')          # Ablage
            fbox(M, F, k0, k1, v1 - 0.1, v1 - 0.07, 0, 0.55, 'Kiosk_Rahmen')                         # Klappe offen
            innen(M, F, k0, k1, Y0, Y0 + 2.4, -0.3, 'laden', rnd, tiefe=1.7)
            # Werbung Edeka unten vorn
            fbox(M, F, 0.12, 0.85, Y0 + 0.2, Y0 + 0.95, 0, 0.015, 'Werbung_Edeka_Gelb')
            fbox(M, F, 0.95, L - 0.12, Y0 + 0.2, Y0 + 0.95, 0, 0.015, 'Werbung_Schwarz')
        elif nm == 'hinten':
            fquad(M, F, 0, L, v0, v1, 0, 'Kiosk_Paneel')
            fquad(M, F, 0.9, 1.75, Y0 + 0.1, Y0 + 2.05, 0.005, 'Kiosk_Rahmen')                         # Tuer
        else:
            fquad(M, F, 0.05, L - 0.05, v0, v1, -0.05, 'Glas_Schaufenster')
            rahmen(M, F, 0.05, L - 0.05, v0, v1, -0.02, 'Kiosk_Rahmen', w=0.04, t=0.05, teil_u=[L / 2], teil_v=[(v0 + v1) / 2])
            for r in range(3):
                for s in range(int((L - 0.1) / 0.24)):
                    u = 0.08 + s * 0.24
                    fbox(M, F, u, u + 0.21, v0 + 0.05 + r * 0.37, v0 + 0.33 + r * 0.37, -0.16, -0.12, f'Zeitschrift_{rnd.randrange(6)}')
            fquad(M, F, 0.05, L - 0.05, v0, v1, -0.2, 'Innen_Wand')
        # Eckstiele
        fbox(M, F, -0.05, 0.05, Y0, Y0 + H, -0.05, 0.05, 'Kiosk_Rahmen')
        # Leuchtkasten 2.15 - 2.55
        lk = 'Kiosk_Leucht_Gelb' if nm in ('vorn', 'links') else 'Kiosk_Leucht_Weiss'
        fbox(M, F, -0.05, L + 0.05, Y0 + 2.15, Y0 + 2.55, 0, 0.08, lk, skip=('innen',))
        fquad(M, F, 0, L, Y0 + 2.15, Y0 + 2.55, 0, 'Kiosk_Paneel')
    # Dach mit Ueberstand
    ov = 0.28
    P = [c - t * (B / 2 + ov) + n * (T / 2 + ov), c + t * (B / 2 + ov) + n * (T / 2 + ov), c + t * (B / 2 + ov) - n * (T / 2 + ov), c - t * (B / 2 + ov) - n * (T / 2 + ov)]
    top = [p + Vector((0, 0, Y0 + H + 0.14)) for p in P]; bot = [p + Vector((0, 0, Y0 + H)) for p in P]
    area = sum(top[i].x * top[(i + 1) % 4].y - top[(i + 1) % 4].x * top[i].y for i in range(4))
    if area < 0: top = top[::-1]; bot = bot[::-1]
    M.face(top, 'Kiosk_Dach'); M.face(bot[::-1], 'Kiosk_Dach')
    for i in range(4):
        j = (i + 1) % 4; M.quad(bot[i], bot[j], top[j], top[i], 'Kiosk_Dach')
    # Unterseite Leuchtkasten / Decke innen, Boden
    M.face([p + Vector((0, 0, Y0 + 2.55)) for p in corners[::-1]], 'Innen_Decke')
    M.face([p + Vector((0, 0, Y0 + 0.11)) for p in corners], 'Innen_Boden')
    ob = to_object(M, 'kiosk_karmarschstr')
    objs = [ob]
    # Schriften
    pos_v = c + n * (T / 2 + 0.09)
    for txt, p, nn, h, col, nmz in [("KIOSK", c + n * (T / 2 + 0.085), n, 0.30, (0.85, 0.05, 0.05), 'KioskRot'),
                                     ("KIOSK", c - t * (B / 2 + 0.085), -t, 0.30, (0.85, 0.05, 0.05), 'KioskRot'),
                                     ("Zeitschriften · Tabak · Lotto", c + t * (B / 2 + 0.085), t, 0.17, (0.1, 0.1, 0.12), 'Dunkel'),
                                     ("EDEKA", c + n * (T / 2 + 0.02) - t * (B / 2 - 0.48), n, 0.17, (0.0, 0.25, 0.6), 'EdekaBlau'),
                                     ("ESSBERG", c + n * (T / 2 + 0.02) + t * 0.45, n, 0.16, (1, 1, 1), 'Weiss')]:
        y = Y0 + 2.24 if h >= 0.17 and txt != 'EDEKA' and txt != 'ESSBERG' else Y0 + 0.5
        if txt.startswith('Zeit'): y = Y0 + 2.27
        sg = {"text": txt, "pos": [p.x, y, -p.y], "richtung": [nn.x, -nn.y], "h": h, "farbe": list(col), "farbname": nmz,
              "font": "arialbd.ttf", "abstand": 0.0, "tiefe": 0.01}
        for r in schild(sg, []):
            if isinstance(r, Mesh): objs.append(to_object(r, 'tafel'))
            else:
                me, m = r; o = bpy.data.objects.new('txt', me); me.materials.clear(); me.materials.append(MATS[m])
                bpy.context.scene.collection.objects.link(o); objs.append(o)
    for o in objs:
        if not o.data.uv_layers: welt_uv(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    path = os.path.join(OUT, 'kiosk_karmarschstr.glb')
    export([ob], path)
    print('EXPORT', path, len(ob.data.polygons))

build()

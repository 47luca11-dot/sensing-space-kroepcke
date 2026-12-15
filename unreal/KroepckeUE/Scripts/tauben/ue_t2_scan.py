# Unreal (Editor-Welt): je Kandidatengruppe Boden abtasten (begehbares Raster), Taubenplätze, Sitzplätze (Dachkanten/Simse/Vordächer)
# und ruhige Bodenplätze in 18–55 m per Linienstrahl suchen -> Import/Tauben/schwaerme/g<NNN>.json (UE-cm)
# Kopfzeile setzt _TB = (von, bis); ausgeführt per tauben/scan_lauf.sh
def _taube_scan(von, bis):
    import unreal, json, math, os, random
    D = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Tauben"
    os.makedirs(os.path.join(D, "schwaerme"), exist_ok=True)
    ring = globals().get("_TB_RING", False)          # Ring-Erweiterung: kandidaten_ring.json, Dateinummern ab 200
    with open(os.path.join(D, "kandidaten_ring.json" if ring else "kandidaten.json"), encoding="utf-8") as fh: K = json.load(fh)
    liste = K["gruppen"] + K["einzel"]; basis = 200 if ring else 0
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(): print("PIE_LAEUFT"); return
    welt = unreal.EditorLevelLibrary.get_editor_world()
    ign = [a for a in unreal.EditorLevelLibrary.get_all_level_actors() if str(a.get_folder_path()).startswith(("Tauben", "Spiel_Laufzeit", "Figuren_Vorschau", "Splat_Test"))]

    def ab(x, y, z0=9000.0, z1=-4000.0):
        h = unreal.SystemLibrary.line_trace_single(welt, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                   True, ign, unreal.DrawDebugTrace.NONE, True)
        if h is None: return None
        t = h.to_tuple()
        if not t[0]: return None
        return (t[4].z, t[6].z)

    def frei(a, b):
        h = unreal.SystemLibrary.line_trace_single(welt, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ign, unreal.DrawDebugTrace.NONE, True)
        return h is None or not h.to_tuple()[0]

    for gi in range(von, min(bis, len(liste))):
        g = liste[gi]; rnd = random.Random(gi * 7 + 1)
        cx, cy = g["x"] * 100, g["z"] * 100; R = g["r"] * 100
        # --- Bodenraster ---
        st = 60.0; ext = R + 250; nx = int(2 * ext / st) + 1
        x0, y0 = cx - ext, cy - ext
        hs = []; nz = []
        for j in range(nx):
            for i in range(nx):
                r = ab(x0 + i * st, y0 + j * st)
                hs.append(r[0] if r else None); nz.append(r[1] if r else 0)
        gueltig = sorted(h for h in hs if h is not None)
        if len(gueltig) < 10:
            print("Gruppe", gi, "ohne Boden"); continue
        boden = gueltig[int(len(gueltig) * 0.3)]
        ok = [1 if (h is not None and abs(h - boden) < 45 and nz[k] > 0.9) else 0 for k, h in enumerate(hs)]
        # Verschieben, falls Mitte im Gebäude: Schwerpunkt begehbarer Zellen im Radius
        zell = [(x0 + (k % nx) * st, y0 + (k // nx) * st) for k in range(len(hs)) if ok[k] and math.hypot(x0 + (k % nx) * st - cx, y0 + (k // nx) * st - cy) < R]
        if len(zell) < max(4, g["n"] * 0.5):
            print("Gruppe", gi, "zu wenig Boden", len(zell)); continue
        # Plätze: Abstand >= 30 cm, Höhe aus Raster
        plaetze = []
        versuche = 0
        while len(plaetze) < g["n"] and versuche < g["n"] * 60:
            versuche += 1
            bx, by = rnd.choice(zell); x = bx + rnd.uniform(-st / 2, st / 2); y = by + rnd.uniform(-st / 2, st / 2)
            # zur Mitte hin dichter
            if math.hypot(x - cx, y - cy) > R * (0.4 + 0.6 * rnd.random()): continue
            if any(math.hypot(x - p[0], y - p[1]) < 30 for p in plaetze): continue
            r = ab(x, y)
            if not r or abs(r[0] - boden) > 45 or r[1] < 0.9: continue
            plaetze.append((round(x, 1), round(y, 1), round(r[0], 1), round(rnd.uniform(-180, 180), 1)))
        # --- Sitzplätze im Ring 18–55 m ---
        sitz = []; ruhig = []
        st2 = 250.0; ext2 = 5500.0; n2 = int(2 * ext2 / st2) + 1
        ring = {}
        for j in range(n2):
            for i in range(n2):
                x, y = cx - ext2 + i * st2, cy - ext2 + j * st2
                d = math.hypot(x - cx, y - cy)
                if d < 1500 or d > ext2: continue
                r = ab(x, y)
                if r: ring[(i, j)] = (x, y, r[0], r[1])
        for (i, j), (x, y, h, n_) in ring.items():
            if h > boden + 300 and n_ > 0.75:                        # erhöht: Dach, Sims, Vordach
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nb = ring.get((i + di, j + dj))
                    if nb and nb[2] < h - 250:
                        # Kante genau suchen
                        # zur Kante laufen; steigt die Fläche zu einer Brüstung/Attika an, auf deren Krone weiter
                        ex, ey, hc = x, y, h
                        for s in range(1, 21):
                            px, py = x + di * st2 * s / 20, y + dj * st2 * s / 20
                            r2 = ab(px, py)
                            if not r2: break
                            if r2[0] > hc + 15 and r2[0] < hc + 160 and r2[1] > 0.7: hc = r2[0]
                            elif abs(r2[0] - hc) > 15: break
                            ex, ey = px, py
                        ex -= di * 12; ey -= dj * 12
                        r3 = ab(ex, ey)
                        if not r3 or abs(r3[0] - hc) > 15: continue
                        yaw = math.degrees(math.atan2(dj, di))
                        sitz.append((round(ex, 1), round(ey, 1), round(r3[0], 1), round(yaw, 1), round(r3[0] - boden, 0)))
                        break
            elif abs(h - boden) < 40 and n_ > 0.9 and rnd.random() < 0.25:
                ruhig.append((round(x, 1), round(y, 1), round(h, 1)))
        rnd.shuffle(sitz); rnd.shuffle(ruhig)
        # Sitzplätze ausdünnen (>= 3 m Abstand), max 40
        sitz2 = []
        for p in sitz:
            if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 300 for q in sitz2): sitz2.append(p)
            if len(sitz2) >= 40: break
        out = dict(id=basis + gi, art=g["arten"], cx=cx, cy=cy, boden=boden, R=R, n=g["n"], raster=dict(x0=x0, y0=y0, st=st, nx=nx,
                   h=[round(h, 1) if h is not None else -99999 for h in hs], ok=ok), plaetze=plaetze, sitz=sitz2, ruhig=ruhig[:40])
        with open(os.path.join(D, "schwaerme", "g%03d.json" % (basis + gi)), "w") as fh: json.dump(out, fh)
        print("Gruppe", basis + gi, g["arten"], "Tauben", len(plaetze), "/", g["n"], "Sitz", len(sitz2), "ruhig", len(ruhig[:40]))
_taube_scan(*_TB)

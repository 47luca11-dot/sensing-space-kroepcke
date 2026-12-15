# Stadtmoebel Georgstrasse nach Street-View-Muster (Pano gjLfA7U2y2DMabJoMhmK_g Blick 70): zwischen den Baeumen der
# zwei Baumreihen Baenke, Kreuzberger Buegel, Doppelkugel-Leuchten + Muelleimer, Digitalstelen. Wiederholbar.
import unreal, json, math, os
eal = unreal.EditorAssetLibrary; ell = unreal.EditorLevelLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
IMP = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\moebel"
DEST = "/Game/Kroepcke/Moebel"
SM = {}
for n in ("bank", "buegel", "leuchte_kugel", "muell", "stele"):
    if not eal.does_directory_exist(DEST + "/" + n):
        t = unreal.AssetImportTask(); t.filename = os.path.join(IMP, n + ".glb"); t.destination_path = DEST + "/" + n
        t.automated = True; t.replace_existing = True; t.save = True; at.import_asset_tasks([t])
    SM[n] = next(m for m in (eal.load_asset(p) for p in eal.list_assets(DEST + "/" + n, recursive=True, include_folder=False)) if isinstance(m, unreal.StaticMesh))
for a in ell.get_all_level_actors():
    if a.get_actor_label().startswith("MOE_"): a.destroy_actor()
baeume = [a for a in ell.get_all_level_actors() if str(a.get_folder_path()) == "Baeume"]
T = sorted([(a.get_actor_location().x / 100, a.get_actor_location().y / 100) for a in baeume])
rows = {'sued': [], 'nord': []}
for x, z in T:
    if x > -35 or not (-80 < z < -10): continue
    off = -0.32 * x + 0.947 * z               # Abstand zur Strassenachse (Richtung 0.947/0.32)
    if -1.5 < off < 4.0: rows['sued'].append((x, z))
    elif -8.5 < off < -5.5: rows['nord'].append((x, z))
w = unreal.EditorLevelLibrary.get_editor_world(); n_ = [0]
def boden(x, z):
    s = unreal.Vector(x * 100, z * 100, 400); e = unreal.Vector(x * 100, z * 100, -600)
    hits = unreal.SystemLibrary.line_trace_multi(w, s, e, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, baeume, unreal.DrawDebugTrace.NONE, True) or []
    for h in hits:
        tu = h.to_tuple(); act = tu[9]
        if act and (str(act.get_folder_path()) in ("Baeume",) or act.get_actor_label().startswith("MOE_")): continue
        return tu[4].z
    return -50.0
def setze(name, x, z, fx, fz, dz=0.0):
    yaw = math.degrees(math.atan2(fz, fx)) - 90
    a = ell.spawn_actor_from_object(SM[name], unreal.Vector(x * 100, z * 100, boden(x, z) + dz), unreal.Rotator(0, 0, yaw))
    n_[0] += 1; a.set_actor_label("MOE_%s_%d" % (name, n_[0])); a.set_folder_path("Moebel_Georgstr")
for seite, R in rows.items():
    R.sort()
    for k in range(len(R) - 1):
        (x0, z0), (x1, z1) = R[k], R[k + 1]; L = math.hypot(x1 - x0, z1 - z0)
        if L > 20: continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L; nx, nz = (-dz, dx) if seite == 'nord' else (dz, -dx)   # n zeigt zur jeweiligen Gehseite
        mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
        if seite == 'sued':
            if k % 3 == 0: setze('bank', mx - dx * 2, mz - dz * 2, -nx, -nz); setze('bank', mx + dx * 2, mz + dz * 2, -nx, -nz)
            elif k % 3 == 1: setze('leuchte_kugel', mx, mz, dx, dz); setze('muell', mx + dx * 1.2, mz + dz * 1.2, dx, dz)
            else: setze('stele', mx, mz, nx, nz)
        else:
            if k % 2 == 0:
                for t in (-2.4, -1.2, 0, 1.2, 2.4): setze('buegel', mx + dx * t, mz + dz * t, dx, dz)
            else: setze('bank', mx, mz, nx, nz); setze('muell', mx + dx * 2.2, mz + dz * 2.2, dx, dz)
        # zwei Buegel neben jedem Baum der Nordreihe
        if seite == 'nord':
            for t in (2.2, 3.4): setze('buegel', x0 + dx * t, z0 + dz * t, dx, dz)
# --- Bahnhofstrasse (Street View gkBm_0Wq4SGzBXBnsu0yjw): Baumreihen beidseits der Passerellen-Oeffnung,
#     unter den Baeumen Buegel und Muelleimer, Baenke an der Westseite, Masten = vorhandene lamp_mast
bh = sorted([(x, z) for x, z in T if -5 < x < 80 and -200 < z < -40], key=lambda p: p[1])
ax = (0.6, -0.8); nrm = (0.8, 0.6)
rowsB = {'west': [], 'ost': []}
for x, z in bh:
    off = nrm[0] * x + nrm[1] * z
    if -38 < off < -31: rowsB['west'].append((x, z))
    elif -18 < off < -12: rowsB['ost'].append((x, z))
for seite, R in rowsB.items():
    R.sort(key=lambda p: p[0] * ax[0] + p[1] * ax[1])
    for k in range(len(R) - 1):
        (x0, z0), (x1, z1) = R[k], R[k + 1]; L = math.hypot(x1 - x0, z1 - z0)
        if L > 16 or L < 4: continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L; nx, nz = (-dz, dx) if seite == 'ost' else (dz, -dx)
        mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
        if k % 3 == 0:
            for t in (-1.8, -0.6, 0.6, 1.8): setze('buegel', mx + dx * t, mz + dz * t, dx, dz)
        elif k % 3 == 1: setze('bank', mx, mz, nx, nz); setze('muell', mx + dx * 2.0, mz + dz * 2.0, dx, dz)
        else: setze('stele', mx, mz, nx, nz)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("Bahnhofstr", {k: len(v) for k, v in rowsB.items()})
print("Reihen", {k: len(v) for k, v in rows.items()}, "Moebel gesetzt:", n_[0])

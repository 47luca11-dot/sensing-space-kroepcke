# Unreal-Python: importiert die Kröpcke-Kachel (±86 m um die Uhr) und baut die Karte /Game/Maps/Kroepcke.
# Aufruf (headless): UnrealEditor-Cmd.exe KroepckeUE.uproject -run=pythonscript -script=Scripts/import_kroepcke.py
import json, math, os, traceback
import unreal

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMP = os.path.join(PROJ, "Import")
LOG = os.path.join(PROJ, "Scripts", "import_log.txt")
NAH = os.path.join(PROJ, "..", "..", "output", "hannover", "web", "assets", "city", "nah", "kroepcke", "nah.json")
REF = os.path.join(PROJ, "..", "..", "output", "hannover", "data", "kroepcke_cycles", "referenz_kameras.json")
PARTS = ["b0", "b1", "b2", "d0", "p0", "w0", "w1", "w2", "w3", "w4"]
MAP = "/Game/Maps/Kroepcke"
KARTE = os.environ.get("KROEPCKE_KARTE") == "1"   # im Editor: Karte bauen + Bilder

_log = open(LOG, "w", encoding="utf-8")
def log(*a):
    s = " ".join(str(x) for x in a)
    _log.write(s + "\n"); _log.flush()
    unreal.log("[kroepcke] " + s)

at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary

def import_file(path, dest):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = dest
    t.automated = True
    t.replace_existing = True
    t.save = True
    at.import_asset_tasks([t])
    objs = list(t.get_editor_property("imported_object_paths") or [])
    return objs

def find_meshes(dest):
    out = []
    for p in eal.list_assets(dest, recursive=True, include_folder=False):
        a = eal.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            out.append(a)
    return out

try:
    # 1) Achsentest: glTF-Punkte (1,0,0),(0,2,0),(0,0,3) m -> UE-Koordinaten
    import_file(os.path.join(IMP, "_achsentest.gltf"), "/Game/Kroepcke/_Achsentest")
    tm = find_meshes("/Game/Kroepcke/_Achsentest")
    M = None
    if tm:
        md = tm[0].get_static_mesh_description(0)
        pts = [md.get_vertex_position(unreal.VertexID(i)) for i in range(md.get_vertex_count())]
        log("Achsentest UE-Punkte:", [(round(p.x, 2), round(p.y, 2), round(p.z, 2)) for p in pts])
        # Spalten: Bild der glTF-Achsen X, Y, Z (in cm je m)
        cols = [None, None, None]
        for p in pts:
            L = math.sqrt(p.x * p.x + p.y * p.y + p.z * p.z)
            if L < 1e-6: continue
            k = int(round(L / 100.0)) - 1
            if 0 <= k < 3: cols[k] = (p.x / L, p.y / L, p.z / L)
        if all(cols): M = cols
    if M is None:
        M = [(0, 1, 0), (0, 0, 1), (1, 0, 0)]  # Rückfall, nur für Licht/Kamera
        log("WARNUNG Achsentest fehlgeschlagen, Rückfall-Matrix")
    log("Achsen glTF->UE:", M)

    def g2u(v, scale=100.0):
        return unreal.Vector(*(scale * (M[0][i] * v[0] + M[1][i] * v[1] + M[2][i] * v[2]) for i in range(3)))

    # 2) Kachel-Teile
    meshes = []
    for p in PARTS:
        f = os.path.join(IMP, "kroepcke_nah_%s.glb" % p)
        dest = "/Game/Kroepcke/Kachel_kroepcke/%s" % p
        ms = find_meshes(dest) if KARTE else []
        if not ms:
            import_file(f, dest)
            ms = find_meshes(dest)
        log("Teil", p, "->", [m.get_path_name() for m in ms])
        for m in ms:
            b = m.get_bounds()
            log("   Bounds Mitte", b.origin, "Halbe", b.box_extent)
        meshes += ms

    if not KARTE:
        raise SystemExit("nur Import (Commandlet); Karte im Editor mit KROEPCKE_KARTE=1")

    # 3) Karte
    les =unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if eal.does_asset_exist(MAP):
        les.load_level(MAP)
        for a in unreal.EditorLevelLibrary.get_all_level_actors():
            a.destroy_actor()
    else:
        les.new_level(MAP)
    ell = unreal.EditorLevelLibrary

    for m in meshes:
        a = ell.spawn_actor_from_object(m, unreal.Vector(0, 0, 0))
        a.set_actor_label("Kroepcke_" + m.get_name())
        a.set_folder_path("Kachel_kroepcke")

    nah = json.load(open(NAH, encoding="utf-8")) if os.path.exists(NAH) else {}
    sun_g = nah.get("sunDir", [-0.52551, 0.64605, 0.55359])   # Richtung ZUR Sonne, Spielframe
    s = g2u(sun_g, 1.0)
    fwd = unreal.Vector(-s.x, -s.y, -s.z)                       # Licht läuft von der Sonne weg
    rot = unreal.MathLibrary.make_rot_from_x(fwd)
    log("Sonne UE fwd", fwd, "rot", rot)

    sun = ell.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000), rot)
    sun.set_actor_label("Sonne_15_30")
    lc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    lc.set_editor_property("intensity", 75000.0)       # Lux, klarer Nachmittag
    lc.set_editor_property("atmosphere_sun_light", True)
    lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    try: lc.set_editor_property("light_source_angle", 0.53)
    except Exception: pass
    try: lc.set_editor_property("cast_ray_traced_shadows", unreal.CastRayTracedShadow.ENABLED)
    except Exception: pass

    ell.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)).set_actor_label("Himmel")
    sky = ell.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
    sky.set_actor_label("Himmelslicht")
    sc = sky.get_component_by_class(unreal.SkyLightComponent)
    sc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    sc.set_editor_property("real_time_capture", True)
    fog = ell.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, -100))
    fog.set_actor_label("Dunst")
    fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fc.set_editor_property("fog_density", 0.012)
    fc.set_editor_property("fog_height_falloff", 0.15)
    fc.set_editor_property("enable_volumetric_fog", True)
    try:
        ell.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0)).set_actor_label("Wolken")
    except Exception as e:
        log("Wolken nicht gesetzt:", e)

    ppv = ell.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_actor_label("Nachbearbeitung")
    ppv.set_editor_property("unbound", True)
    st = ppv.get_editor_property("settings")
    for k, v in [("override_auto_exposure_method", True), ("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
                 ("override_auto_exposure_bias", True), ("auto_exposure_bias", 12.0),
                 ("override_dynamic_global_illumination_method", True),
                 ("dynamic_global_illumination_method", unreal.DynamicGlobalIlluminationMethod.LUMEN),
                 ("override_reflection_method", True), ("reflection_method", unreal.ReflectionMethod.LUMEN),
                 ("override_lumen_final_gather_quality", True), ("lumen_final_gather_quality", 2.0),
                 ("override_lumen_scene_lighting_quality", True), ("lumen_scene_lighting_quality", 2.0),
                 ("override_vignette_intensity", True), ("vignette_intensity", 0.25),
                 ("override_bloom_intensity", True), ("bloom_intensity", 0.4)]:
        try: st.set_editor_property(k, v)
        except Exception as e: log("PP", k, e)
    ppv.set_editor_property("settings", st)

    # Spieler-Start + Kameras aus den Referenzansichten des Browser-Spiels
    def qrot(q, v):
        x, y, z, w = q
        ix = w * v[0] + y * v[2] - z * v[1]; iy = w * v[1] + z * v[0] - x * v[2]
        iz = w * v[2] + x * v[1] - y * v[0]; iw = -x * v[0] - y * v[1] - z * v[2]
        return (ix * w + iw * -x + iy * -z - iz * -y, iy * w + iw * -y + iz * -x - ix * -z,
                iz * w + iw * -z + ix * -y - iy * -x)
    ref = json.load(open(REF, encoding="utf-8"))
    first = None
    for name, vw in ref["views"].items():
        pos = g2u(vw["pos"])
        f = g2u(qrot(vw["quat"], (0, 0, -1)), 1.0)
        r = unreal.MathLibrary.make_rot_from_x(f)
        cam = ell.spawn_actor_from_class(unreal.CineCameraActor, pos, r)
        cam.set_actor_label("Kamera_" + name)
        cam.set_folder_path("Kameras")
        first = first or (pos, r)
    ps = ell.spawn_actor_from_class(unreal.PlayerStart, first[0], unreal.Rotator(0, 0, first[1].yaw))
    ps.set_actor_label("Start")

    les.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log("FERTIG, Karte", MAP)
    _log.close()
    exec(open(os.path.join(PROJ, "Scripts", "shots.py"), encoding="utf-8").read(),
         {"__file__": os.path.join(PROJ, "Scripts", "shots.py"), "__name__": "shots"})
except SystemExit as e:
    log(str(e)); _log.close()
except Exception:
    log("FEHLER", traceback.format_exc()); _log.close()

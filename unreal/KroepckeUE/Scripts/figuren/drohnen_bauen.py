"""Mos Drohnen in Unreal (zu spiel/drohnen.py): Import, Materialien, Töne und Komponenten in BP_FigurSpieler.
Vorher: python drohnen_dateien.py (legt Import/drohne/ an). Wiederholbar (vorhandene Assets/Komponenten bleiben, Materialien
werden neu verdrahtet). Läuft im offenen Editor (Python-Konsole / Remote) oder als Kommandolauf, wenn kein Editor offen ist:
UnrealEditor-Cmd.exe KroepckeUE.uproject -run=pythonscript -script=<diese Datei> -unattended -nosplash
Schreibt Scripts/spiel/drohnen_daten.json (Drehung des Modells: Nase -> +X, aus der Achsen-Probe abgeleitet)."""
import unreal, os, json

eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
IMP = os.path.join(PROJ, "Import", "drohne")
DST = "/Game/Drohnen"; MAT = DST + "/Mat"
BP = "/Game/Figuren/_Basis/BP_FigurSpieler"
N = 14; RINGE = 8
LOG = []


def log(*a):
    s = "DROHNEN " + " ".join(str(x) for x in a); LOG.append(s); unreal.log(s)


def setz(o, **k):
    for a, b in k.items():
        try: o.set_editor_property(a, b)
        except Exception as e: log("hinweis", type(o).__name__, a, str(e)[:100])


def _laden(p):
    """does_asset_exist meldet während PIE fälschlich False -> direkt laden"""
    try: return unreal.load_asset(p)
    except Exception: return None


# ---------------- Import ----------------
def importieren(datei, ziel_name):
    """glb/wav importieren -> Asset DST/ziel_name (StaticMesh bzw. SoundWave)"""
    ziel = DST + "/" + ziel_name
    if _laden(ziel): return _laden(ziel)
    ordner = DST + "/Import/" + ziel_name
    t = unreal.AssetImportTask()
    setz(t, filename=os.path.join(IMP, datei), destination_path=ordner, automated=True, replace_existing=True, save=False)
    if datei.endswith(".wav"): setz(t, destination_name=ziel_name)
    at.import_asset_tasks([t])
    pfade = [str(p) for p in t.get_editor_property("imported_object_paths")]
    if not pfade: pfade = list(eal.list_assets(ordner, recursive=True, include_folder=False))
    art = unreal.SoundWave if datei.endswith(".wav") else unreal.StaticMesh
    a = next((x for x in (eal.load_asset(p.split(".")[0]) for p in pfade) if isinstance(x, art)), None)
    if a is None: log("FEHLER Import", datei, pfade); return None
    alt = a.get_path_name().split(".")[0]
    if not eal.rename_asset(alt, ziel): log("FEHLER umbenennen", alt, ziel); return a
    log("importiert", datei, "->", ziel)
    return unreal.load_asset(ziel)


def achsen(probe):
    """glTF-Achse -> UE-Achse aus der Probe (Quader x 0,1 / y 0,2 / z 0,3 m): {ue_index: (vorzeichen, gltf_index)}"""
    b = probe.get_bounding_box(); mn, mx = b.min, b.max
    m = {}
    for i, (lo, hi) in enumerate(((mn.x, mx.x), (mn.y, mx.y), (mn.z, mx.z))):
        groesse = hi - lo; g = min(range(3), key=lambda k: abs(groesse - (10, 20, 30)[k]))
        m[i] = (-1 if abs(lo) > abs(hi) else 1, g)
    log("Probe-Bounds", mn, mx, "Achsen", m)
    return m


def gltf_zu_ue(m, v):
    return [m[i][0] * v[m[i][1]] for i in range(3)]


def kreuz(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


# ---------------- Materialien ----------------
def material(name, blend, unlit, zwei, code=None, ein=(), params=(), lit=None, alpha=None):
    """alpha: zweiter HLSL-Code (float) -> Opacity (für BLEND_TRANSLUCENT)"""
    p = MAT + "/" + name
    m = _laden(p) or at.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    setz(m, blend_mode=blend, two_sided=zwei, shading_model=unreal.MaterialShadingModel.MSM_UNLIT if unlit else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    if blend != unreal.BlendMode.BLEND_OPAQUE: setz(m, used_with_static_lighting=False)
    q = {}
    y = 0
    for pn, art, wert in params:                          # ("Farbe", "v", (r,g,b)) / ("Len", "s", 10.0)
        if art == "v":
            e = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -900, y)
            setz(e, parameter_name=pn, default_value=unreal.LinearColor(*wert, 1.0))
        else:
            e = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, y)
            setz(e, parameter_name=pn, default_value=float(wert))
        q[pn] = e; y += 120
    for n in ein:
        cls = dict(UV=unreal.MaterialExpressionTextureCoordinate, N=unreal.MaterialExpressionVertexNormalWS,
                   V=unreal.MaterialExpressionCameraVectorWS, Dist=unreal.MaterialExpressionPixelDepth, Zeit=unreal.MaterialExpressionTime,
                   P=unreal.MaterialExpressionLocalPosition, Nrm=unreal.MaterialExpressionVertexNormalWS,
                   Cam=unreal.MaterialExpressionCameraVectorWS, Tiefe=unreal.MaterialExpressionPixelDepth,
                   W=unreal.MaterialExpressionWorldPosition)[n]
        q[n] = MEL.create_material_expression(m, cls, -900, y); y += 120
    if lit:
        lit(m)
    elif code:
        cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 0)
        setz(cu, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, code=code)
        ins = []
        for n in q:
            ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
        cu.set_editor_property("inputs", ins)
        for n, e in q.items(): MEL.connect_material_expressions(e, "", cu, n)
        MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        if alpha:
            ca = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 300)
            setz(ca, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, code=alpha)
            ins = []
            for n in q:
                ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
            ca.set_editor_property("inputs", ins)
            for n, e in q.items(): MEL.connect_material_expressions(e, "", ca, n)
            MEL.connect_material_property(ca, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(m); eal.save_loaded_asset(m, False)
    return m


def materialien():
    ADD, OPQ, TRN = unreal.BlendMode.BLEND_ADDITIVE, unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_TRANSLUCENT
    # Bodenflecken/Ringe: TRANSLUCENT statt ADDITIVE, sonst übersteuert Orange auf hellem Schnee zu Weiß (PIE-Test 10.12.)
    def chrom(m):
        c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
        setz(c, constant=unreal.LinearColor(0.83, 0.85, 0.87, 1.0))
        k1 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 150); setz(k1, r=1.0)
        k2 = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 250); setz(k2, r=0.16)
        MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(k1, "", unreal.MaterialProperty.MP_METALLIC)
        MEL.connect_material_property(k2, "", unreal.MaterialProperty.MP_ROUGHNESS)
    M = {}
    M["chrom"] = material("M_Drohne_Chrom", OPQ, False, False, lit=chrom)
    M["auge"] = material("M_Drohne_Auge", OPQ, True, False, "return Farbe.rgb;", (), [("Farbe", "v", (5.0, 2.6, 0.4))])
    # Lichtkegel (Mos kegelMaterial): Spitze v=0, Ende v=1; Blick quer dichter als Ränder, Scanlinien laufen
    M["kegel"] = material("M_Drohne_Kegel", ADD, True, True, r"""
float vH = saturate(-P.z / 100.0);                   // lokale Lage statt UV (Import bringt keine UVs mit)
// Flächennormale aus der Weltposition: VertexNormalWS liefert in diesem Unlit-Material 0 (PIE-Test 10.12.)
float3 Nd = normalize(cross(ddx(W), ddy(W)));
float rim = abs(dot(Nd, normalize(V)));
float a = pow(rim, 2.0) * (1.0 - smoothstep(0.55, 1.0, vH)) * (0.35 + 0.65 * (1.0 - vH));
a *= (0.75 + 0.25 * sin(vH * Len * 6.0 - Zeit * 9.0)) * smoothstep(0.0, 0.04, vH);
a *= smoothstep(120.0, 600.0, Dist);
return Farbe.rgb * max(a, 0.0) * 0.5;""", ("P", "W", "V", "Dist", "Zeit"), [("Farbe", "v", (2.6, 1.35, 0.2)), ("Len", "s", 10.0)])
    # Lichtfleck (Mos fleckMaterial): weiche Ellipse, nach außen laufender Scan-Ring, Randlinie
    FL = r"""
float r = length(P.xy) / 100.0;
float a = (1.0 - smoothstep(0.55, 1.0, r)) * 0.55;
a += exp(-pow((r - frac((Zeit + Phase) * 0.7)) / 0.05, 2.0)) * 0.35 * (1.0 - r);
a += exp(-pow((r - 0.93) / 0.035, 2.0)) * 0.3;
"""
    M["fleck"] = material("M_Drohne_Fleck", TRN, True, True, FL + "return Farbe.rgb * (0.6 + 0.6 * saturate(a));", ("P", "Zeit"),
                          [("Farbe", "v", (2.0, 1.0, 0.16)), ("Phase", "s", 0.0)], alpha=FL + "return saturate(a) * step(r, 1.0) * 0.85;")
    M["ring"] = material("M_Drohne_Ring", TRN, True, True, "return Farbe.rgb;", ("P",), [("Farbe", "v", (1.0, 0.1, 0.05)), ("Innen", "s", 0.96)],
                         alpha=r"""float r = length(P.xy) / 100.0;
return smoothstep(Innen - 0.008, Innen, r) * (1.0 - smoothstep(0.992, 1.0, r)) * saturate(dot(Farbe.rgb, 1.0) * 4.0);""")
    # Fang-Säule (fang.js): nach unten laufende Bänder, senkrechte Streben, oben schwächer
    M["saeule"] = material("M_Fang_Saeule", ADD, True, True, r"""
float v = saturate(P.z / 100.0); float u = atan2(P.y, P.x) / 6.2832 + 0.5;
float band = smoothstep(0.55, 1.0, sin((v * 9.0 + Zeit * 2.6) * 6.2832) * 0.5 + 0.5);
float streben = smoothstep(0.92, 1.0, abs(sin(u * 6.2832 * 8.0)));
return Farbe.rgb * (0.012 + 0.07 * band + 0.13 * streben) * (1.0 - v * 0.8);""", ("P", "Zeit"), [("Farbe", "v", (1.0, 0.1, 0.05))])
    M["strahl"] = material("M_Fang_Strahl", ADD, True, True, "return Farbe.rgb;", (), [("Farbe", "v", (1.0, 0.1, 0.05))])
    log("Materialien", sorted(M))
    return M


# ---------------- Töne ----------------
def toene():
    for datei, name, schleife in (("drohne_summen.wav", "S_Drohne_Summen", True), ("drohne_lock.wav", "S_Drohne_Lock", False),
                                  ("drohne_piep.wav", "S_Drohne_Piep", False)):
        s = importieren(datei, name)
        if s: setz(s, looping=schleife); eal.save_loaded_asset(s, False)
    p = DST + "/ATT_Drohne"
    a = _laden(p) or at.create_asset("ATT_Drohne", DST, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    s = a.get_editor_property("attenuation")
    setz(s, attenuate=True, spatialize=True, distance_algorithm=unreal.AttenuationDistanceModel.NATURAL_SOUND,
         attenuation_shape_extents=unreal.Vector(250, 0, 0), falloff_distance=6000.0)
    a.set_editor_property("attenuation", s); eal.save_loaded_asset(a, False)


# ---------------- Komponenten in BP_FigurSpieler ----------------
def komponenten(SM, M):
    bp = unreal.load_asset(BP)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    BFL = unreal.SubobjectDataBlueprintFunctionLibrary
    def alle():
        return {str(BFL.get_variable_name(BFL.get_data(h))): h for h in sds.k2_gather_subobject_data_for_blueprint(bp)}
    namen = alle(); eltern = namen.get("CapsuleComponent")
    if eltern is None: log("FEHLER: keine CapsuleComponent", sorted(namen)); return False
    neu = 0
    def hol(name, cls):
        nonlocal neu
        if name in namen: return BFL.get_object(BFL.get_data(namen[name]))
        h, fehler = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=eltern, new_class=cls, blueprint_context=bp))
        if not BFL.is_handle_valid(h): log("FEHLER add", name, fehler); return None
        sds.rename_subobject(h, unreal.Text(name)); neu += 1
        return BFL.get_object(BFL.get_data(h))
    def frei(o):
        """Weltlage absolut (folgt nicht der Figur), unsichtbar, ohne Kollision"""
        for k in ("absolute_location", "absolute_rotation", "absolute_scale"):
            try: o.set_editor_property(k, True)
            except Exception: pass
        try: o.set_absolute(True, True, True)
        except Exception as e: log("hinweis set_absolute", str(e)[:80])
        setz(o, visible=False)
    def mesh(name, sm, mat, schatten=False):
        o = hol(name, unreal.StaticMeshComponent)
        if o is None: return
        frei(o)
        setz(o, static_mesh=sm, cast_shadow=schatten, receives_decals=False, generate_overlap_events=False, can_character_step_up_on=unreal.CanBeCharacterBase.ECB_NO)
        if mat: setz(o, override_materials=[mat])
        try: o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        except Exception: pass
        try: o.set_collision_profile_name("NoCollision")
        except Exception: pass
    for i in range(N):
        s = "%02d" % i
        mesh("Drohne_" + s, SM["drohne"], M["chrom"], True)
        mesh("Drohne_Auge_" + s, unreal.load_asset("/Engine/BasicShapes/Sphere"), M["auge"])
        mesh("Drohne_Kegel_" + s, SM["kegel"], M["kegel"])
        mesh("Drohne_Fleck_" + s, SM["flaeche"], M["fleck"])
    for i in range(RINGE): mesh("Drohne_Ring_%d" % i, SM["flaeche"], M["ring"])
    mesh("Fang_Ring", SM["flaeche"], M["ring"]); mesh("Fang_Rand", SM["flaeche"], M["ring"])
    mesh("Fang_Saeule", SM["zylinder"], M["saeule"]); mesh("Fang_Strahl", SM["zylinder"], M["strahl"])
    L = hol("Drohne_Licht", unreal.SpotLightComponent)
    if L:
        frei(L); setz(L, visible=True, intensity=0.0, attenuation_radius=2600.0, outer_cone_angle=20.0, inner_cone_angle=9.0, cast_shadows=False)
        try: L.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
        except Exception as e: log("hinweis intensity_units", str(e)[:80])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    ok = eal.save_loaded_asset(bp, False)
    log("BP_FigurSpieler: %d neue Komponenten, gespeichert %s" % (neu, ok))
    return ok


def main():
    if not os.path.exists(os.path.join(IMP, "drohne.glb")): log("FEHLER: erst Scripts/figuren/drohnen_dateien.py ausführen"); return
    SM = dict(drohne=importieren("drohne.glb", "SM_Drohne"), fern=importieren("drohne_fern.glb", "SM_Drohne_Fern"),
              kegel=importieren("kegel.glb", "SM_Drohne_Kegel"), zylinder=importieren("zylinder.glb", "SM_Drohne_Zylinder"),
              flaeche=importieren("flaeche.glb", "SM_Drohne_Flaeche"), probe=importieren("probe.glb", "SM_Drohne_Probe"))
    if not all(SM.values()): log("FEHLER Meshes", {k: bool(v) for k, v in SM.items()}); return
    M = materialien()
    for k in ("drohne", "fern"):
        sm = SM[k]; sm.set_material(0, M["chrom"]); eal.save_loaded_asset(sm, False)
    for k, mk in (("kegel", "kegel"), ("zylinder", "saeule"), ("flaeche", "ring")):
        SM[k].set_material(0, M[mk]); eal.save_loaded_asset(SM[k], False)
    # Drehung des Modells: Nase (glTF -Z) -> +X, oben (glTF +Y) -> +Z
    m = achsen(SM["probe"])
    nase = gltf_zu_ue(m, [0, 0, -1]); oben = gltf_zu_ue(m, [0, 1, 0]); rechts = kreuz(oben, nase)
    # inverse Drehung = Transponierte: Bild von +X ist (nase.x, rechts.x, oben.x) ...
    x2 = unreal.Vector(nase[0], rechts[0], oben[0]); z2 = unreal.Vector(nase[2], rechts[2], oben[2])
    r = unreal.MathLibrary.make_rot_from_xz(x2, z2)
    b = SM["drohne"].get_bounding_box()
    daten = dict(rot_mesh=[round(r.roll, 3), round(r.pitch, 3), round(r.yaw, 3)], achsen={str(k): v for k, v in m.items()},
                 nase_ue=nase, oben_ue=oben, y_nach_z=(m[2] == (1, 1)), drohne_min=[b.min.x, b.min.y, b.min.z], drohne_max=[b.max.x, b.max.y, b.max.z])
    json.dump(daten, open(os.path.join(PROJ, "Scripts", "spiel", "drohnen_daten.json"), "w", encoding="utf-8"), indent=1)
    log("Daten", daten)
    if not daten["y_nach_z"]: log("WARNUNG: glTF +Y landet nicht auf UE +Z -> Kegel/Säule/Flächen in drohnen.py drehen")
    toene()
    komponenten(SM, M)
    eal.save_directory(DST, only_if_is_dirty=True, recursive=True)
    log("fertig")


try:
    if globals().get("NUR_MATERIAL"): materialien()
    else: main()
finally:
    open(os.path.join(PROJ, "Saved", "drohnen_bauen.log"), "w", encoding="utf-8").write("\n".join(LOG))

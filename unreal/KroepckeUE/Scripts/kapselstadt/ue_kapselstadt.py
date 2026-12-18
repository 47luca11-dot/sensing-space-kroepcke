"""Baut im Mini-Projekt Prolog_Bau: /Game/Prolog/Kapselstadt (Meshes, Texturen, Materialien) und das Zusatz-Level /Game/Prolog/L_Kapselstadt.
Das Spiel lädt es über spiel/dachkapseln.py neben die Bestandskarte; an der Karte selbst ändert sich nichts. Aufruf: kapselstadt/bau.sh [nurlevel]
KAPSEL TAUSCHEN: neue Kapsel als FBX nach Import/kapselstadt/fbx/SM_KS_K_<Name>.fbx (Ursprung Mitte unten, Tür +X, Slots wie KS_*) und bau.sh."""
import unreal, json, os, math, glob
P = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE"; Q = os.path.join(P, "Import", "kapselstadt")
Z = "/Game/Prolog/Kapselstadt"; DA = "/Game/Prolog/Dach"; LV = "/Game/Prolog/L_Kapselstadt"; LEDS = 32; NURLEVEL = os.path.exists(os.path.join(Q, "nurlevel.flag"))
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary; V = unreal.Vector; MP = unreal.MaterialProperty; CT = unreal.CustomMaterialOutputType
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TEX = {"T_KS_Masken": "m", "T_KS_Normal": "n", "T_KS_Holz": "f", "T_KS_Holz_N": "n", "T_KS_Rost": "f", "T_KS_Schilder": "f", "T_KS_Fenster": "f"}


def importiere(dateien, ziel, opt=None):
    ts = []
    for f in dateien:
        t = unreal.AssetImportTask(); t.set_editor_property("filename", f); t.set_editor_property("destination_path", ziel)
        for k, v in (("automated", True), ("replace_existing", True), ("save", False)): t.set_editor_property(k, v)
        if opt: t.set_editor_property("options", opt())
        ts.append(t)
    at.import_asset_tasks(ts)


def fbx():
    o = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False)): o.set_editor_property(k, v)
    d = o.static_mesh_import_data
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("generate_lightmap_u_vs", False), ("import_uniform_scale", 1.0), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)): d.set_editor_property(k, v)
    return o


class Mat:
    def __init__(s, n):
        p = Z + "/" + n
        if eal.does_asset_exist(p): eal.delete_asset(p)
        s.m = at.create_asset(n, Z, unreal.Material, unreal.MaterialFactoryNew()); s.y = -900
    def E(s, c, x=-900, **k):
        s.y += 130; e = MEL.create_material_expression(s.m, c, x, s.y)
        for a, b in k.items(): e.set_editor_property(a, b)
        return e
    def sk(s, n, w): return s.E(unreal.MaterialExpressionScalarParameter, parameter_name=n, default_value=float(w))
    def tex(s, n, uv=None):
        t = s.E(unreal.MaterialExpressionTextureSample, -600, texture=eal.load_asset(Z + "/Tex/" + n)); a = TEX[n]
        t.set_editor_property("sampler_type", {"m": unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, "n": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "f": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR}[a])
        if uv: MEL.connect_material_expressions(uv, "", t, "UVs")
        return t
    def hlsl(s, code, aus, **ein):
        c = s.E(unreal.MaterialExpressionCustom, -250, output_type=aus, code=code); L = []
        for n in ein: i = unreal.CustomInput(); i.set_editor_property("input_name", n); L.append(i)
        c.set_editor_property("inputs", L)
        for n, q in ein.items():
            e, pin = q if isinstance(q, tuple) else (q, "")
            if not MEL.connect_material_expressions(e, pin, c, n): print("  NICHT VERBUNDEN", n)
        return c
    def fertig(s, **an):
        for p, e in an.items():
            if not MEL.connect_material_property(e, "", getattr(MP, "MP_" + p)): print("  ANSCHLUSS FEHLT", p)
        for n in ("used_with_nanite", "used_with_instanced_static_meshes"): s.m.set_editor_property(n, True)
        MEL.recompile_material(s.m); eal.save_loaded_asset(s.m); return s.m


KOPF = """
float h1 = frac(P * 7.13 + .31), h2 = frac(P * 31.7), h3 = frac(P * 91.3); float alt = lerp(-.06, .36, h3 * h3 * h3);            // wie verkommen diese eine Kapsel ist
float rost = saturate((alt + VC.r * .40 + VC.g * .07 + (M2.b - .5) * .30 - M1.r) * 8.0);
float lauf = saturate((M1.g - .60) * 2.8) * (.3 + .7 * VC.g) * saturate(alt * 3.2);
float dreck = saturate((.25 + .95 * VC.g) * (.30 + .45 * M2.r + .45 * M2.b));
"""
FARBE = KOPF + """
static const float3 L[12] = { float3(.44,.40,.29), float3(.10,.23,.21), float3(.33,.07,.03), float3(.16,.20,.07), float3(.45,.27,.05), float3(.25,.27,.27), float3(.05,.12,.23), float3(.50,.47,.39), float3(.20,.10,.07), float3(.08,.17,.11), float3(.37,.17,.06), float3(.28,.32,.30) };
static const float3 T[6] = { float3(.05,.16,.30), float3(.30,.30,.27), float3(.10,.17,.09), float3(.42,.17,.05), float3(.20,.14,.09), float3(.32,.05,.04) };
float3 c; int a = int(Art + .5); float f = .72 + .56 * VC.b;
if (a == 0) { int i = int(h1 * 12); if (VC.b > .9) i = (i + 5) % 12; c = L[i] * f; c = lerp(c, dot(c, float3(.3,.6,.1)) * float3(1.08,1.02,.92), .06 + .26 * M2.b); }
else if (a == 1) c = float3(.30,.305,.30) * f * (.8 + .4 * M2.r);
else if (a == 2) { return RO * (.55 + .9 * VC.b) * lerp(1, .5, dreck); }
else if (a == 3) c = float3(.075,.078,.082) * f;
else if (a == 4) { c = T[int(frac(P * 17.9 + VC.b * 5.3) * 6)] * (.8 + .5 * M2.r); rost = 0; lauf *= .5; }
else if (a == 5) { c = HO * (.6 + .7 * VC.b); rost = 0; lauf *= .4; }
else { c = float3(.016,.016,.018); rost = 0; lauf = 0; }
float3 roh = RO * .95; c = lerp(c, c * .55 + roh * .25, saturate((alt + VC.r * .40 + VC.g * .07 + (M2.b - .5) * .30 + .07 - M1.r) * 8.0));       // dunkler Saum um Abplatzer
c = lerp(c, roh * .75, lauf * .75); c = lerp(c, roh, rost); return c * lerp(float3(1,1,1), float3(.40,.36,.30), dreck);
"""
RAU = KOPF + """
int a = int(Art + .5); float r = a == 0 ? .52 : a == 1 ? .42 : a == 3 ? .5 : a == 4 ? .82 : a == 6 ? .6 : .9; float m = a == 1 ? .55 : a == 3 ? .6 : 0; if (a == 2 || a == 4 || a == 5 || a == 6) rost = a == 2 ? 1 : 0;
return float3(saturate(lerp(r, .93, max(rost, dreck * .7)) + (M2.r - .5) * .15), m * (1 - rost) * (1 - dreck * .6), 1);
"""


def materialien():
    MI = {}; F3 = CT.CMOT_FLOAT3; F2 = CT.CMOT_FLOAT2; F1 = CT.CMOT_FLOAT1; TC = unreal.MaterialExpressionTextureCoordinate; PIR = unreal.MaterialExpressionPerInstanceRandom; VC = unreal.MaterialExpressionVertexColor
    M = Mat("M_KS"); u1 = M.E(TC, u_tiling=.5, v_tiling=.5); u2 = M.E(TC, u_tiling=.17, v_tiling=.17); u3 = M.E(TC, u_tiling=1.0, v_tiling=1.0); ein = dict(P=M.E(PIR), VC=M.E(VC), M1=(M.tex("T_KS_Masken", u1), "RGB"), M2=(M.tex("T_KS_Masken", u2), "RGB"), Art=M.sk("Art", 0))
    c = M.hlsl(FARBE, F3, RO=(M.tex("T_KS_Rost", u3), "RGB"), HO=(M.tex("T_KS_Holz", u3), "RGB"), **ein); q = M.hlsl(RAU, F3, **ein); r = M.E(unreal.MaterialExpressionComponentMask, 0, r=True, g=False, b=False, a=False); m = M.E(unreal.MaterialExpressionComponentMask, 0, r=False, g=True, b=False, a=False)
    for x in (r, m): MEL.connect_material_expressions(q, "", x, "")
    no = M.hlsl("int a = int(Art + .5); float3 n = a == 5 ? NH : NB; n.xy *= a == 4 || a == 6 ? .25 : 1.0; return normalize(n);", F3, NB=(M.tex("T_KS_Normal", u1), "RGB"), NH=(M.tex("T_KS_Holz_N", u3), "RGB"), Art=ein["Art"]); mu = M.fertig(BASE_COLOR=c, ROUGHNESS=r, METALLIC=m, NORMAL=no)
    for k, a in (("KS_Lack", 0), ("KS_Blech", 1), ("KS_Rost", 2), ("KS_Stahl", 3), ("KS_Plane", 4), ("KS_Holz", 5), ("KS_Gummi", 6)):
        p = Z + "/MI_" + k; mi = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_" + k, Z, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, mu); MEL.set_material_instance_scalar_parameter_value(mi, "Art", float(a)); eal.save_loaded_asset(mi); MI[k] = mi
    # Schilder: 32 Felder, je Kapsel und Schild ein anderes
    S = Mat("M_KS_Schild"); uv = S.hlsl("int i = int(frac(P * 71.3 + VC.b * 13.7) * 32); return (float2(i % 4, i / 4) + clamp(UV, .01, .99)) / float2(4, 8);", F2, P=S.E(PIR), VC=S.E(VC), UV=S.E(TC)); t = S.tex("T_KS_Schilder", uv)
    MI["KS_Schild"] = S.fertig(BASE_COLOR=S.hlsl("return T * .8;", F3, T=(t, "RGB")), ROUGHNESS=S.E(unreal.MaterialExpressionConstant, r=.7))
    # Fenster: gut 40 % bewohnt und hell, Fernseher flackern; der Rest blindes, dreckiges Glas
    W = Mat("M_KS_Fenster"); e = dict(P=W.E(PIR), VC=W.E(VC), UV=W.E(TC)); uv = W.hlsl("float q = frac(P * 53.7 + VC.b * 17.3); int i = int(frac(q * 29.0) * 8); return (float2(i % 4, i / 4) + clamp(UV, .01, .99)) / float2(4, 2);", F2, **e); t = W.tex("T_KS_Fenster", uv)
    em = W.hlsl("float q = frac(P * 53.7 + VC.b * 17.3); if (q > An) return float3(0,0,0); int i = int(frac(q * 29.0) * 8); float b = .45 + frac(q * 311.0) * .9; if (i == 2 || i == 7) b *= .62 + .38 * sin(Z * 9.1 + q * 400) * sin(Z * 3.7 + q * 90); else if (frac(q * 77.0) < .07) b *= step(.25, frac(sin(floor(Z * 11 + q * 60)) * 43.7)); return pow(T, 1.15) * b * K;", F3, P=e["P"], VC=e["VC"], T=(t, "RGB"), Z=W.E(unreal.MaterialExpressionTime), An=W.sk("Anteil", .44), K=W.sk("Leuchtkraft", 60000.0))
    MI["KS_Fenster"] = W.fertig(BASE_COLOR=W.hlsl("float q = frac(P * 53.7 + VC.b * 17.3); return lerp(float3(.018,.021,.022), float3(.10,.09,.07), frac(q * 13.0) * .6);", F3, P=e["P"], VC=e["VC"]), ROUGHNESS=W.E(unreal.MaterialExpressionConstant, r=.22), EMISSIVE_COLOR=em); return MI


namen = sorted(os.path.basename(f)[:-4] for f in glob.glob(Q + "/fbx/SM_KS_*.fbx"))
if not NURLEVEL or not eal.does_asset_exist(Z + "/M_KS"):
    importiere([f for n in TEX for f in glob.glob(Q + "/tex/" + n + ".*")], Z + "/Tex")
    for n, a in TEX.items():
        t = eal.load_asset(Z + "/Tex/" + n); t.set_editor_property("srgb", a == "f")
        if a != "f": t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if a == "n" else unreal.TextureCompressionSettings.TC_BC7)
        if a == "n": t.set_editor_property("flip_green_channel", True)
        eal.save_loaded_asset(t)
    MI = materialien(); importiere([Q + "/fbx/" + n + ".fbx" for n in namen], Z, fbx)
    for n in namen:
        s = eal.load_asset(Z + "/" + n); ns = s.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", True); s.set_editor_property("nanite_settings", ns)
        for i, sl in enumerate(s.get_editor_property("static_materials")):
            k = str(sl.get_editor_property("material_slot_name")); m = next((MI[q] for q in MI if k.startswith(q)), None); s.set_material(i, m or MI["KS_Stahl"])
            if not m: print("  Slot unbekannt", n, k)
        unreal.EditorStaticMeshLibrary.remove_collisions(s); eal.save_loaded_asset(s); b = s.get_bounds(); print("Mesh", n, [round(getattr(b.origin, c) / 100, 2) for c in "xyz"], [round(getattr(b.box_extent, c) / 50, 2) for c in "xyz"])

SM = {n[6:]: eal.load_asset(Z + "/" + n) for n in namen}; SM["Block"] = eal.load_asset("/Engine/BasicShapes/Cube"); MA = {}
for f in ("gruen", "gelb", "rot"):          # eigene, sonnenhelle Kopien (Sonne im Spiel 16.500, die alten LEDs mit 60 waren bei Tag unsichtbar)
    for n, w in (("MI_LED_", 90000.0), ("MI_Lichthof_", 6000.0)):
        if not eal.does_asset_exist(Z + "/" + n + f): eal.duplicate_asset(DA + "/" + n + f, Z + "/" + n + f)
        mi = eal.load_asset(Z + "/" + n + f); MEL.set_material_instance_scalar_parameter_value(mi, "Leuchtkraft", w); eal.save_loaded_asset(mi)
J = json.load(open(os.path.join(Q, "instanzen.json")))["instanzen"]; lm = eal.load_asset(DA + "/SM_Dach_Kapsel_StatusLED"); fl = eal.load_asset("/Engine/BasicShapes/Plane")
for f in ("gruen", "gelb", "rot"):
    for i in J.pop("LED_" + f, []):
        if (int(i[0]) * 7919 + int(i[1]) * 104729 + int(i[2]) * 31) % 100 >= LEDS: continue
        k = "LED_" + f + ("_%02d" % min(13, int(math.hypot(i[0] + 1100, i[1] - 4950) / 2800)) if f == "gruen" else "")       # 14 Ringe: Lichterwelle am Prolog-Ende
        J.setdefault(k, []).append(i[:5] + [3.2, 3.2, 3.2]); J.setdefault("HOF" + k[3:], []).append(i[:5] + [1, 1, 1]); SM[k] = lm; SM["HOF" + k[3:]] = fl; MA[k] = eal.load_asset(Z + "/MI_LED_" + f); MA["HOF" + k[3:]] = eal.load_asset(Z + "/MI_Lichthof_" + f)
if eal.does_asset_exist(LV): LES.load_level(LV); [EAS.destroy_actor(a) for a in EAS.get_all_level_actors() if a.actor_has_tag("DachKapseln")]
else: print("Level neu", LES.new_level(LV))
SD = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SL = unreal.SubobjectDataBlueprintFunctionLibrary; summe = 0
for t, L in sorted(J.items()):
    if t not in SM or not SM[t]: print("FEHLT", t); continue
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V(0, 0, 0)); a.set_actor_label("KS_" + t); a.root_component.set_editor_property("mobility", unreal.ComponentMobility.STATIC); a.set_folder_path("Kapselstadt/" + {"K": "Kapseln", "E": "Fassade", "V": "Verbindungen", "X": "Kleinteile"}.get(t[0] if t[1] == "_" else "", "Technik"))
    tags = ["DachKapseln", "DachBlock" if t == "Block" else "DachTeil"] + (["DachLED" + t[-3:]] if t.startswith("LED_gruen") else ["DachHOF" + t[-3:]] if t.startswith("HOF_gruen") else []); a.tags = tags
    p = unreal.AddNewSubobjectParams(); p.set_editor_property("parent_handle", SD.k2_gather_subobject_data_for_instance(a)[0]); p.set_editor_property("new_class", unreal.InstancedStaticMeshComponent); h, _ = SD.add_new_subobject(p); o = SL.get_object(SL.get_data(h))
    o.set_editor_property("mobility", unreal.ComponentMobility.STATIC); o.set_static_mesh(SM[t]); o.set_collision_profile_name("BlockAll" if t == "Block" else "NoCollision")
    if t == "Block": o.set_editor_property("visible", False)
    if t in MA: o.set_material(0, MA[t])
    if t == "Block" or t in MA: o.set_cast_shadow(False)
    if t[:2] not in ("K_", "E_"):
        for n in ("affect_distance_field_lighting", "affect_dynamic_indirect_lighting"): o.set_editor_property(n, False)
    o.add_instances([unreal.Transform(V(*i[:3]), unreal.Rotator(0, i[4], i[3]), V(*i[5:])) for i in L], False, True); a.set_actor_hidden_in_game(True); summe += len(L); print(t, o.get_instance_count(), "von", len(L))
print("KAPSELSTADT gespeichert", LES.save_current_level(), summe)

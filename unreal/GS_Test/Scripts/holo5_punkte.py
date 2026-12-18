# holo5_punkte.py (16.12.2026): echte 3D-Punkte der Stadt für den Holo-Modus (Luca: „tatsächlich Punkte, die im Raum schweben, so wie damals im Browser“).
# Daten: KroepckeUE/Scripts/holo_punkte/punkte_prep.py -> Import/holo5. Wird von holo4_bau.py aufgerufen.
#  - M_HoloPunkt: jedes Viereck liest Ort, Helligkeit und Flächenrichtung eines Punkts aus T_HoloPunkte und steht dort im Raum (Parallaxe, Größe nach
#    Entfernung, leichtes Schweben, ein Teil löst sich von den Flächen). Dichte nach Entfernung mit weicher Schwelle -> kein Aufploppen.
#  - M_PP_HoloLeer: macht die echte Stadt schwarz (vor der Transparenz), Ausrüstung/NPCs/Tauben (Stencil 5) bleiben stehen.
#  - L_HoloPunkte: Instanzen der Seiten, nach Schwelle gruppiert (Component-Tag R<rho> für die Zeichen-Entfernung).
# MPC_Holo4: V28 (halbe Punktgröße cm, kleinste halbe Größe px, Schein, Durchblick hinter Wände)  V29 (Punktabstand px, Klumpen, lose Punkte, Schweben cm)
#            V31, V32 (Scan-Ort m, Sekunden seit dem Scan; zwei Wellen)  V33 (Sichtkreis m, Anteil Restpunkte, Scan-Gedächtnis s, Wellentempo m/s)
#            V34 (Scan-Brille N auf 0..1, Grundhelligkeit der Kapseln ohne Scan, Helligkeit bei Tag, -)
#            V30 (Helligkeit, Helligkeit in der Ferne, Reichweite cm, Dicke der Flächen cm)
import unreal, json, math
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; IMP = R + "\\Import\\holo5\\"; DA = "/Game/Spiel/Holo4/Daten"
EIMER = (0.0, 0.06, 0.12, 0.3, 0.7, 1.5, 2.8, 5.0, 8.0, 11.0, 16.0, 22.0); GR = (32, 64, 128, 256, 512, 1024, 1536, 2048, 4096, 8192)

GEM = r"""
struct Hp {
  float h1(uint n) { n = n * 747796405u + 2891336453u; n = ((n >> ((n >> 28) + 4u)) ^ n) * 277803737u; n = (n >> 22) ^ n; return (n >> 8) * (1.0 / 16777216.0); }
  float h13(float3 p) { p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float2 scan(float3 p, float4 S, float4 C, float h) {                         // x aufgedeckt, y Wellenfront (Taste F, spiel/scan.py)
    float ds = distance(p, S.xyz), f = S.w - ds / C.w; if (f < 0.0 || f > C.z + 1.0) return 0.0;
    float r = 1.0 - smoothstep(125.0, 150.0, ds + 20.0 * h); return float2(r * (1.0 - smoothstep(0.0, 0.7, f - (C.z - 3.7 + 3.0 * h))), r * exp(-f * 5.0));
  }
  float vn(float3 p) {
    float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h13(i), h13(i + float3(1, 0, 0)), f.x), lerp(h13(i + float3(0, 1, 0)), h13(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(h13(i + float3(0, 0, 1)), h13(i + float3(1, 0, 1)), f.x), lerp(h13(i + float3(0, 1, 1)), h13(i + float3(1, 1, 1)), f.x), f.y), f.z);
  }
};
Hp k; float4 HA = MaterialCollection0.Vectors[0], A0 = MaterialCollection0.Vectors[28], A1 = MaterialCollection0.Vectors[29], A2 = MaterialCollection0.Vectors[30];
int si = (int)round(UV1.x) + (int)round(UV1.y) * 512; float I = 0.0, a = 0.0, lum = 0.0, ext = 3.0; float3 p = 0.0; uint id = (uint)round(I2.x) + (uint)si; int dup = (int)round(I3.y);
float h0 = k.h1(id * 8u + (uint)dup), h1 = k.h1(id * 8u + 3u + (uint)dup * 977u), h2 = k.h1(id * 8u + 5u + (uint)dup * 613u), h3 = k.h1(id * 8u + 7u + (uint)dup * 331u);
float4 BR = MaterialCollection0.Vectors[34]; bool kap = I3.z > 0.5; float an = kap ? max(HA.x, BR.x) : HA.x;      // Kapseln zeigt auch die Scan-Brille (N)
[branch] if (an > 0.001 && si < (int)round(I2.y)) {
  float4 t = TP.Load(int3((int)(id % 4096u), (int)(id / 4096u), 0)); int m = (int)round(t.w); lum = (m & 63) / 63.0; int ri = m >> 6;
  float3 N = normalize(float3(ri / 9 - 1, (ri / 3) % 3 - 1, ri % 3 - 1) + 1.0e-4);
  float3 tl = t.xyz * I1;                              // Dachkapseln: Muster um die Hochachse gedreht (I4 = cos, sin)
  if (kap) { tl = float3(tl.x * I4.x - tl.y * I4.y, tl.x * I4.y + tl.y * I4.x, tl.z); N = float3(N.x * I4.x - N.y * I4.y, N.x * I4.y + N.y * I4.x, N.z); lum *= 0.75 + 0.5 * k.h13(I0 * 1.7); }
  float3 pw = I0 + tl;                                                        // m, Welt
  float4 SC = MaterialCollection0.Vectors[33]; float2 sa = k.scan(pw, MaterialCollection0.Vectors[31], SC, h1), sb = k.scan(pw, MaterialCollection0.Vectors[32], SC, h1);
  // Luca 16.12.: im Holo-Modus sieht man von allein nur den Nahkreis, der Rest muss mit F gescannt werden
  float front = max(sa.y, sb.y), sicht = max(max(saturate((1.0 - distance(pw, MaterialCollection0.Vectors[7].yzw * 0.01) / SC.x - 0.45 * h1) * 6.0), h3 > 1.0 - SC.y ? 0.35 : 0.0), max(sa.x, sb.x));
  if (kap && HA.x < 0.5) sicht = max(sicht, BR.y);
  float rho = lerp(I2.z, I3.x, (si + 0.5) / max(I2.y, 1.0)), T = HA.y;
  // früh aussortieren, was sicher nicht zu sehen ist (die Menge der Punkte kostet, nicht ihre Fläche)
  float3 pg = pw * 100.0 - CP; float dg = length(pg), zg = dot(pg, View.ViewForward), qg = 800.0 * View.ViewToClip[0][0] / (A1.x * max(dg - 100.0, 60.0) * 0.01);
  bool drin = zg > -100.0 && abs(dot(pg, View.ViewRight)) * View.ViewToClip[0][0] < zg * 1.06 + 160.0 && abs(dot(pg, View.ViewUp)) * View.ViewToClip[1][1] < zg * 1.06 + 160.0;
  [branch] if (drin && sicht > 0.01 && rho < qg * qg * 1.45) {
  if (dup > 0) {                                                             // Verdichtung nah: derselbe Punkt, in der Fläche versetzt
    float3 t1 = normalize(abs(N.z) < 0.9 ? cross(N, float3(0, 0, 1)) : cross(N, float3(1, 0, 0))), t2 = cross(N, t1);
    pw += (t1 * (h1 - 0.5) + t2 * (h2 - 0.5)) * 0.30;
  }
  float3 w1 = float3(sin(T * (0.25 + 0.3 * h1) + h2 * 40.0), cos(T * (0.22 + 0.3 * h2) + h3 * 40.0), sin(T * (0.27 + 0.3 * h3) + h1 * 40.0));
  pw += (N * (h0 * A2.w) + w1 * A1.w) * 0.01;                                // Fläche hat Dicke, jeder Punkt schwebt leicht
  float lose = step(h3, A1.z * (kap ? 0.4 : 1.0)); float h4 = frac(h3 / max(A1.z, 1.0e-4));
  pw += lose * (N * lerp(0.06, 0.9, h4 * h4) + float3(h0 - 0.5, h1 - 0.5, h2 - 0.5) * 0.35 + w1 * 0.07);
  p = pw * 100.0 - CP; float d = length(p), z = dot(p, View.ViewForward); float fpx = 800.0 * View.ViewToClip[0][0];
  float q = fpx / (A1.x * max(d, 60.0) * 0.01), dens = q * q * lerp(1.0, smoothstep(0.28, 0.74, k.vn(pw / 0.85 + 50.0)) * 1.4, A1.y);
  float s = saturate((dens - rho) / max(0.35 * dens, 1.0e-5)) * (1.0 - smoothstep(0.7, 1.0, d / max(A2.z, 1.0)));
  if (z > 12.0 && s * sicht > 0.01) {
    float cpx = 2.0 * z / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x);  // cm je Render-Pixel
    float a0 = A0.x * (0.6 + 0.8 * h1 * h1) * (0.5 + 0.5 * s); a = max(a0, A0.y * cpx); a *= 1.0 + 0.7 * front; ext = lerp(1.7, 3.0, smoothstep(0.9, 2.4, a0 / (A0.y * cpx)));
    I = (HA.x > 0.001 ? HA.x : BR.x * BR.z) * A2.x * (0.16 + 1.25 * lum * lum) * (0.40 + 1.25 * h2 * h2) * s * lerp(1.0, A2.y, smoothstep(600.0, 12000.0, d)) * smoothstep(25.0, 120.0, z) * lerp(1.0, 0.55, lose) * sicht * (1.0 + 2.5 * front);
    if (kap) I *= lerp(0.10, 1.0, smoothstep(-0.15, 0.15, dot(N, -p) / max(d, 1.0)));      // Rückseiten der Kapseln nur andeuten
  }
  }
}
"""
WPO = GEM + "if (I <= 0.0) return -DW; float2 c = (UV0 * 2.0 - 1.0) * a * ext; return p + View.ViewRight * c.x + View.ViewUp * c.y - DW;"
FARBE = GEM + r"""
return float4((kap ? float3(1.0, 0.07, 0.05) : float3(0.03, 0.34, 1.0)) * I, ext);      // rot = in NOON unsichtbar, nur die Ausrüstung zeigt es (Luca 16.12.)
//                             // reines Blau; die Farbe nach Helligkeit macht M_PP_Holo4 (b - r), Warmes fällt dort weg
"""
PIX = r"""
float2 c = (UV0 * 2.0 - 1.0) * V.a; float q = max(abs(c.x), abs(c.y)); float4 A0 = MaterialCollection0.Vectors[28];
float kern = 1.0 - smoothstep(0.75, 1.15, q), schein = exp(-dot(c, c) * 0.55) * A0.z * (1.0 - smoothstep(0.7 * V.a, V.a, q));
float hinter = PD - SD.r; float tol = 25.0 + 0.009 * PD;                     // knapp hinter der Fläche zählt noch als Fläche
float vis = lerp(1.0, A0.w * exp(-max(hinter - tol, 0.0) / 1800.0), saturate((hinter - tol) / 12.0));
if (CD.r < 1.0e5) vis *= 1.0 - saturate((PD - CD.r - 6.0) / 6.0);            // hinter Figuren verdeckt
return V.rgb * (kern + schein) * vis;
"""
LEER = r"""
float4 HA = MaterialCollection0.Vectors[0]; float3 o = S0.rgb; if (HA.x < 0.001) return o;
bool teil = abs(S3.r - 5.0) < 1.5 && S2.r < 1.0e5 && S2.r < S1.r + 6.0 + S1.r * 0.004;
return teil ? o * lerp(1.0, S3.r > 5.5 ? 0.09 : 0.42, HA.x) : o * (1.0 - HA.x);                  // helle Stoffe/Federn dämpfen, sonst brennt das Hologramm weiß aus
"""


KOERPER = r"""
float4 HA = MaterialCollection0.Vectors[0]; if (HA.x < 0.001) return 0.0;
float w = max(length(ddx(LP)), length(ddy(LP))), lv = max(log2(max(w * 3.0, 1.0) / 1.0), 0.0), l0 = floor(lv), f = lv - l0; float g = 0.0;
[loop] for (int i = 0; i < 2; i++) {                                           // zwei Rastergrößen überblenden: gleich dicht auf jede Entfernung, ohne Sprung
  float s = 1.0 * exp2(l0 + i); float3 c = floor(LP / s), h = frac(sin(float3(dot(c, float3(127.1, 311.7, 74.7)), dot(c, float3(269.5, 183.3, 246.1)), dot(c, float3(113.5, 271.9, 124.6)))) * 43758.5453);
  float d = length(LP / s - c - 0.28 - 0.44 * h);
  g += (i == 0 ? 1.0 - f : f) * (1.0 - smoothstep(0.16, 0.36, d)) * step(0.45, h.y) * (0.45 + 0.9 * h.x * h.x);
}
return float3(0.03, 0.34, 1.0) * g * HA.x * 2.6 * saturate(1.0 - (PD - SD.r - 5.0) / 3.0);      // Kleidung ist im Material bis 3 cm aufgeblasen: knapp darunter zählt noch
"""


def koerper(X0, D, coll, log):
    """M_HoloKoerper: Overlay für NPCs und Tauben, Leuchtpunkte fest am Körper (Position vor dem Skinning). M_PP_Holo4 erkennt sie am Blau"""
    E = unreal; n = "M_HoloKoerper"; p = D + "/" + n; m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, D, E.Material, E.MaterialFactoryNew()); MEL.delete_all_material_expressions(m)
    for k_, v in (("blend_mode", E.BlendMode.BLEND_ADDITIVE), ("shading_model", E.MaterialShadingModel.MSM_UNLIT), ("used_with_skeletal_mesh", True), ("used_with_morph_targets", True), ("disable_depth_test", True), ("translucency_pass", E.MaterialTranslucencyPass.MTP_AFTER_DOF)):
        try: m.set_editor_property(k_, v)
        except Exception as e: log("FEHLER Material", k_, e)
    y = [0]; L = MEL.connect_material_expressions; pn = {}
    def X(c): y[0] += 70; return MEL.create_material_expression(m, getattr(E, "MaterialExpression" + c), -900, y[0])
    vi = X("VertexInterpolator"); L(X("PreSkinnedPosition"), "", vi, ""); pn["LP"] = vi
    e = X("CollectionParameter"); e.set_editor_property("collection", coll); e.set_editor_property("parameter_name", "V0"); pn["MPC"] = e
    pn["PD"] = X("PixelDepth"); e = X("SceneTexture"); e.set_editor_property("scene_texture_id", E.SceneTextureId.PPI_SCENE_DEPTH); pn["SD"] = e
    fa = X0(X, KOERPER, E.CustomMaterialOutputType.CMOT_FLOAT3, pn, ["LP", "MPC", "PD", "SD"])
    ea = X("EyeAdaptationInverse"); c1 = X("Constant"); c1.set_editor_property("r", 1.0); en = MEL.get_material_expression_input_names(ea); L(fa, "", ea, en[0]); L(c1, "", ea, en[1])
    MEL.connect_material_property(ea, "", E.MaterialProperty.MP_EMISSIVE_COLOR); MEL.recompile_material(m); eal.save_loaded_asset(m); log(n, "gebaut")


def drohne_rot(D, log):
    """M_DrohnePunkteRot: Kopie von M_DrohnePunkte in Rot. Drohnen sind in NOON unsichtbar, nur die Ausrüstung zeigt sie (Luca, 16.12.)"""
    E = unreal; n = "M_DrohnePunkteRot"; p = D + "/" + n; q = "/Game/Spiel/Effekte/v7/M_DrohnePunkte"; alt = "float3(0.55, 0.80, 1.25)"
    if eal.does_asset_exist(p): eal.delete_asset(p)
    m = eal.duplicate_asset(q, p); k = MEL.get_material_property_input_node(m, E.MaterialProperty.MP_EMISSIVE_COLOR)
    while k and not isinstance(k, E.MaterialExpressionCustom): k = next((x for x in MEL.get_inputs_for_material_expression(m, k) if x), None)
    c = k.get_editor_property("code") if k else ""
    if c.count(alt) != 1: log("FEHLER", n, "Farbe im Code nicht gefunden"); return
    k.set_editor_property("code", c.replace(alt, "float3(1.60, 0.11, 0.08)")); MEL.recompile_material(m); eal.save_loaded_asset(m); log(n, "gebaut")


def glas_weg(D, log):
    """M_HoloGlasWeg: unsichtbar. Im Holo-Modus kommt es auf alle Glas-Slots (holo.glas5), sonst löscht die warme Spiegelung der echten Scheiben die Fensterpunkte"""
    E = unreal; n = "M_HoloGlasWeg"; p = D + "/" + n; m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, D, E.Material, E.MaterialFactoryNew()); MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", E.BlendMode.BLEND_MASKED); c = MEL.create_material_expression(m, E.MaterialExpressionConstant, -300, 0); c.set_editor_property("r", 0.0)
    MEL.connect_material_property(c, "", E.MaterialProperty.MP_OPACITY_MASK); MEL.recompile_material(m); eal.save_loaded_asset(m); log(n, "gebaut")


def mat(X0, name, D, coll, log, passe):
    """M_HoloPunkt: additiv, unlit, ohne Tiefentest (Verdeckung rechnet PIX selbst, damit Punkte hinter Wänden schwach durchscheinen)"""
    p = D + "/" + name; m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew()); MEL.delete_all_material_expressions(m)
    for k_, v in (("blend_mode", unreal.BlendMode.BLEND_ADDITIVE), ("shading_model", unreal.MaterialShadingModel.MSM_UNLIT), ("two_sided", True), ("disable_depth_test", True),
                  ("used_with_instanced_static_meshes", True), ("translucency_pass", passe)):
        try: m.set_editor_property(k_, v)
        except Exception as e: log("FEHLER Material", k_, e)
    y = [0]; L = MEL.connect_material_expressions; pn = {}; E = unreal; C = E.CustomMaterialOutputType
    def X(c): y[0] += 70; return MEL.create_material_expression(m, getattr(E, "MaterialExpression" + c), -1200, y[0])
    wp = X("WorldPosition"); wp.set_editor_property("world_position_shader_offset", E.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS); pn["CP"] = X("CameraPositionWS")
    e = X("Subtract"); L(wp, "", e, "A"); L(pn["CP"], "", e, "B"); pn["DW"] = e
    for i in (0, 1): e = X("TextureCoordinate"); e.set_editor_property("coordinate_index", i); pn["UV%d" % i] = e
    e = X("TextureObjectParameter"); e.set_editor_property("parameter_name", "TP"); e.set_editor_property("texture", eal.load_asset(DA + "/T_HoloPunkte")); e.set_editor_property("sampler_type", E.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); pn["TP"] = e
    for i in range(5): e = X("PerInstanceCustomData3Vector"); e.set_editor_property("data_index", i * 3); pn["I%d" % i] = e
    e = X("CollectionParameter"); e.set_editor_property("collection", coll); e.set_editor_property("parameter_name", "V0"); pn["MPC"] = e
    G = ["UV1", "TP", "I0", "I1", "I2", "I3", "I4", "CP", "MPC"]
    vi = X("VertexInterpolator"); L(X0(X, FARBE, C.CMOT_FLOAT4, pn, G), "", vi, ""); pn["V"] = vi
    for n_, sid in (("SD", E.SceneTextureId.PPI_SCENE_DEPTH), ("CD", E.SceneTextureId.PPI_CUSTOM_DEPTH)): e = X("SceneTexture"); e.set_editor_property("scene_texture_id", sid); pn[n_] = e
    pn["PD"] = X("PixelDepth"); fa = X0(X, PIX, C.CMOT_FLOAT3, pn, ["V", "UV0", "PD", "SD", "CD", "MPC"])
    ea = X("EyeAdaptationInverse"); c1 = X("Constant"); c1.set_editor_property("r", 1.0); en = MEL.get_material_expression_input_names(ea); L(fa, "", ea, en[0]); L(c1, "", ea, en[1])
    MEL.connect_material_property(ea, "", E.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(X0(X, WPO, C.CMOT_FLOAT3, pn, G + ["UV0", "DW"]), "", E.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(m); eal.save_loaded_asset(m); log(name, "gebaut, Vertex-Instruktionen", MEL.get_statistics(m).get_editor_property("num_vertex_shader_instructions")); return m


def leer(X0, D, coll, log):
    n = "M_PP_HoloLeer"; p = D + "/" + n; m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, D, unreal.Material, unreal.MaterialFactoryNew()); MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS); m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
    y = [0]; st = unreal.SceneTextureId; pn = {}
    def X(c): y[0] += 70; return MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -900, y[0])
    for kn, sid in (("S0", st.PPI_POST_PROCESS_INPUT0), ("S1", st.PPI_SCENE_DEPTH), ("S2", st.PPI_CUSTOM_DEPTH), ("S3", st.PPI_CUSTOM_STENCIL)): e = X("SceneTexture"); e.set_editor_property("scene_texture_id", sid); pn[kn] = e
    e = X("CollectionParameter"); e.set_editor_property("collection", coll); e.set_editor_property("parameter_name", "V0"); pn["MPC"] = e
    MEL.connect_material_property(X0(X, LEER, unreal.CustomMaterialOutputType.CMOT_FLOAT3, pn, list(pn)), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR); MEL.recompile_material(m); eal.save_loaded_asset(m); log(n, "gebaut")


def importieren(f, ziel, n):
    t = unreal.AssetImportTask()
    for k_, v in (("filename", IMP + f), ("destination_path", ziel), ("destination_name", n), ("automated", True), ("save", True), ("replace_existing", True)): t.set_editor_property(k_, v)
    AT.import_asset_tasks([t]); return list(t.get_editor_property("imported_object_paths"))


def daten(log, neu=False):
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for g in GR:
        n = "SM_HoloQuads_%d" % g
        if not eal.does_asset_exist(DA + "/" + n):
            importieren(n + ".glb", DA + "/Imp%d" % g, n); sm = None
            for a in eal.list_assets(DA + "/Imp%d" % g, True):
                o = eal.load_asset(a.split(".")[0])
                if isinstance(o, unreal.StaticMesh): sm = o; eal.rename_asset(a.split(".")[0], DA + "/" + n)
            ns = sm.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", False); sm.set_editor_property("nanite_settings", ns); bs = sub.get_lod_build_settings(sm, 0)
            for k_, v in (("use_full_precision_u_vs", True), ("remove_degenerates", False), ("recompute_normals", False), ("recompute_tangents", False), ("generate_lightmap_u_vs", False)): bs.set_editor_property(k_, v)
            sub.set_lod_build_settings(sm, 0, bs); eal.save_loaded_asset(sm)
        b = eal.load_asset(DA + "/" + n).get_bounds(); log(n, "UV", sub.get_num_uv_channels(eal.load_asset(DA + "/" + n), 0), "Hülle", b.origin, b.box_extent)
    if neu or not eal.does_asset_exist(DA + "/T_HoloPunkte"): log("Textur", importieren("T_HoloPunkte.exr", DA, "T_HoloPunkte"))      # HOLO_DATEN_NEU=1 nach punkte_prep.py
    t = eal.load_asset(DA + "/T_HoloPunkte")
    for k_, v in (("srgb", False), ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS), ("never_stream", True), ("compression_settings", unreal.TextureCompressionSettings.TC_HDR), ("filter", unreal.TextureFilter.TF_NEAREST), ("max_texture_size", 0)):
        if t.get_editor_property(k_) != v: t.set_editor_property(k_, v)
    eal.save_loaded_asset(t); log("T_HoloPunkte", t.blueprint_get_size_x(), t.blueprint_get_size_y())


def level(D, m, log):
    V = unreal.Vector; LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); SD = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SL = unreal.SubobjectDataBlueprintFunctionLibrary
    J = json.load(open(IMP + "seiten.json")); z = D + "/L_HoloPunkte"
    if eal.does_asset_exist(z): eal.delete_asset(z)
    LES.new_level(z); G = {}
    for s, off, n, r0, r1, cx, cy, cz, hx, hy, hz, kp in J["seiten"]:
        g = next(x for x in GR if n <= x); L = [(0, r0, r1)]
        if s >= 3 and not kp: L += [(k_, 32.0 + (k_ - 1) * 27.0 + r0 - 5.0, 32.0 + (k_ - 1) * 27.0 + r1 - 5.0) for k_ in (1, 2, 3, 4)]      # nah: jeden Punkt viermal versetzt wiederholen
        for dup, a, b in L:
            e = (max(i for i, x in enumerate(EIMER) if a >= x) if not dup else 100 + int(a // 9)) + 1000 * kp
            G.setdefault((e, g), []).append((off, n, a, b, cx, cy, cz, hx, hy, hz, dup, kp, 1.0, 0.0))
    for off, n, r0, r1, cx, cy, cz, hx, hy, hz, c, s in J["kaps"]: G.setdefault((1200 + int(r0), next(x for x in GR if n <= x)), []).append((off, n, r0, r1, cx, cy, cz, hx, hy, hz, 0, 1, c, s))
    ges = 0
    for (e, g), L in sorted(G.items()):
        a = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, V(0, 0, 0)); a.set_actor_label("HP_%d_%d" % (e, g)); a.tags = ["HoloPunkte"] + (["HoloKapseln"] if e >= 1000 else []); a.set_actor_enable_collision(False)
        a.root_component.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        p = unreal.AddNewSubobjectParams(); p.set_editor_property("parent_handle", SD.k2_gather_subobject_data_for_instance(a)[0]); p.set_editor_property("new_class", unreal.InstancedStaticMeshComponent)
        h, _ = SD.add_new_subobject(p); o = SL.get_object(SL.get_data(h)); o.set_editor_property("mobility", unreal.ComponentMobility.STATIC); o.set_static_mesh(eal.load_asset(DA + "/SM_HoloQuads_%d" % g)); o.set_material(0, m)
        o.set_collision_profile_name("NoCollision"); o.set_cast_shadow(False); o.set_num_custom_data_floats(15)
        for k_, v in (("visible_in_ray_tracing", False), ("affect_distance_field_lighting", False), ("affect_dynamic_indirect_lighting", False), ("receives_decals", False), ("translucency_sort_priority", 100)):
            try: o.set_editor_property(k_, v)
            except Exception: pass
        o.set_editor_property("component_tags", ["R%.4f" % min(x[2] for x in L)])
        o.add_instances([unreal.Transform(V(x[4] * 100, x[5] * 100, x[6] * 100), unreal.Rotator(0, 0, 0), V((abs(x[12]) * x[7] + abs(x[13]) * x[8]) * 2 + 1, (abs(x[13]) * x[7] + abs(x[12]) * x[8]) * 2 + 1, x[9] * 2 + 1)) for x in L], False, True)      # Würfel 1 m, + 1 m Luft für schwebende Punkte
        for i, x in enumerate(L):
            for j, v in enumerate((x[4], x[5], x[6], x[7], x[8], x[9], x[0], x[1], x[2], x[3], x[10], x[11], x[12], x[13], 0.0)): o.set_custom_data_value(i, j, float(v), False)
        a.set_actor_hidden_in_game(True); ges += o.get_instance_count()
    ok = LES.save_current_level(); log("Level", z, "Gruppen", len(G), "Instanzen", ges, "gespeichert", ok)
    if not ok: raise RuntimeError("FEHLER: Level nicht gespeichert (alte umap gleicher Version noch da?)")

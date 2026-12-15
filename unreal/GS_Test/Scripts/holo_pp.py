# holo_pp.py (05.12.): MPC_Holo + M_PP_Holo bauen (Postprocess, nach Tonemapping) für den Hologramm-Modus (Taste Ö) des Kröpcke-Spiels.
# Look nach Lucas Referenzen (Foto 05:08): monochrom, Relief/Prägung, glühende Konturen, Kachelmosaik fest auf den Flächen, Gebäude schattiert und undurchsichtig,
# Bildblöcke springen zwischen realistisch / Relief / Mosaik / Konturen (Binärcode auf Wunsch entfernt), Glitch-Stöße verschieben Streifen. Anvisiertes Objekt (Custom Stencil 7):
# punktierte Umrandung, Eckklammern (Rechteck aus MPC) und Linie zum Steckbrief.
# MPC_Holo: V0 = (Anteil 0..1, Zeit s, Glitch 0..1, Block-Seed), V1 = Rechteck des Ziels (u0, v0, u1, v1), V2 = (Ziel aktiv, Typ, Panel-u, Panel-v)
# Bauen: GS_Test (gs2_lauf_holo.ps1 holo_pp.py), dann Content/Spiel/Holo/*.uasset nach KroepckeUE kopieren.
import unreal, time, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\gs2_log.txt"; T0 = time.time()
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); D = "/Game/Spiel/Holo"
open(LOG, "w").close()


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


GLYPH = "int gx = (int)floor(saturate(U.x) * 2.999), gy = (int)floor(saturate(1.0 - U.y) * 4.999); int bits = D > 0.5 ? 0x749A : 0x7B6F; float bit = (bits >> (gy * 3 + gx)) & 1;"
CODE = r"""
float4 P0 = MaterialCollection0.Vectors[0], RQ = MaterialCollection0.Vectors[1], Q = MaterialCollection0.Vectors[2];
float H = P0.x, T = P0.y, G = P0.z, SEED = P0.w;
float3 orig = SceneTextureLookup(UV, 14, false).rgb;
if (H < 0.001) return orig;
float2 px = 1.0 / VS;
// --- Glitch: Streifen springen seitlich, einzelne Bloecke werden kurz negativ ---
float tq = floor(T * 11.0), sl = floor(UV.y * 42.0 + frac(sin(tq) * 91.7) * 6.0);
float hs = frac(sin(sl * 12.9898 + tq * 78.233) * 43758.5453);
float2 uv = UV;
if (hs < 0.15 * G) uv.x += (frac(sin(sl * 3.7 + tq) * 9187.3) - 0.5) * 0.07 * G;
uv.x += (frac(sin(floor(T * 23.0)) * 437.5) - 0.5) * 0.002 * G;
uv = clamp(uv, px, 1.0 - px);
float3 c = SceneTextureLookup(uv, 14, false).rgb;
float lum = saturate(dot(c, float3(0.299, 0.587, 0.114)));
float d = SceneTextureLookup(uv, 1, false).r;
float3 n = normalize(SceneTextureLookup(uv, 8, false).rgb + 1e-5);
// --- Kanten aus Tiefe und Normalen ---
float dl = SceneTextureLookup(uv - float2(px.x, 0), 1, false).r, dr = SceneTextureLookup(uv + float2(px.x, 0), 1, false).r;
float du = SceneTextureLookup(uv - float2(0, px.y), 1, false).r, dd = SceneTextureLookup(uv + float2(0, px.y), 1, false).r;
float3 nl = normalize(SceneTextureLookup(uv - float2(px.x, 0), 8, false).rgb + 1e-5), nr = normalize(SceneTextureLookup(uv + float2(px.x, 0), 8, false).rgb + 1e-5);
float3 nu = normalize(SceneTextureLookup(uv - float2(0, px.y), 8, false).rgb + 1e-5), nd = normalize(SceneTextureLookup(uv + float2(0, px.y), 8, false).rgb + 1e-5);
float ed = saturate((abs(dl + dr - 2 * d) + abs(du + dd - 2 * d)) / (d * 0.010) - 0.35);
float ne = saturate((2.0 - dot(nl, nr) - dot(nu, nd)) * 2.2 - 0.12);
bool himmel = d > 1.0e6;
float edge = himmel ? 0.0 : saturate(max(ed, ne)) * saturate(1.6 - d / 60000.0);
// --- Praegung aus der Helligkeit (wie Relief) und gluehende Konturen ---
float la = dot(SceneTextureLookup(uv - px * 1.5, 14, false).rgb, float3(0.299, 0.587, 0.114));
float lb = dot(SceneTextureLookup(uv + px * 1.5, 14, false).rgb, float3(0.299, 0.587, 0.114));
float lx = dot(SceneTextureLookup(uv + float2(px.x * 1.5, 0), 14, false).rgb, float3(0.299, 0.587, 0.114)) - dot(SceneTextureLookup(uv - float2(px.x * 1.5, 0), 14, false).rgb, float3(0.299, 0.587, 0.114));
float ly = dot(SceneTextureLookup(uv + float2(0, px.y * 1.5), 14, false).rgb, float3(0.299, 0.587, 0.114)) - dot(SceneTextureLookup(uv - float2(0, px.y * 1.5), 14, false).rgb, float3(0.299, 0.587, 0.114));
float relief = saturate(0.5 + (la - lb) * 2.6);
float glut = saturate(length(float2(lx, ly)) * 3.0 - 0.05);
// --- Kachelmosaik fest auf den Flaechen (Weltkoordinaten, je nach Flaechenrichtung), wie die Figur ---
float3 an = abs(n); float3 P = WP;
float2 pu = an.z > max(an.x, an.y) ? P.xy : (an.x > an.y ? P.yz : P.xz);
float sc = exp2(floor(log2(max(1.0, d / 1600.0))));
float2 kc = frac(pu / (9.0 * sc)) * 2 - 1; float km = max(abs(kc.x), abs(kc.y));
float klicht = km > 0.66 ? (kc.y - kc.x > 0 ? 1.4 : 0.45) : 1.0;
float kachel = km < 0.88 ? 1.0 : 0.0;
float hc = frac(sin(dot(floor(pu / (9.0 * sc)), float2(12.9898, 78.233))) * 43758.5453);
// --- Bildbloecke wechseln den Look ---
// (09:15 ruhiger: Grundlook ueberall = schattiert + leichte Praegung + Konturen; nur wenige Bloecke wechseln, bei Glitch mehr)
float bt = floor(T * 0.45 + SEED);
float2 bb = floor(UV * float2(6.0, 4.0) + float2(frac(sin(bt) * 13.1), frac(sin(bt * 1.7) * 7.3)));
float hb = frac(sin(dot(bb, float2(41.3, 289.1)) + bt * 17.17) * 43758.5);
float anders = 0.07 + 0.35 * G;                       // Anteil der Bloecke mit anderem Look
float hw = hb / max(anders, 1e-3);                    // 0..1 innerhalb der wechselnden Bloecke
float3 g;
float grau = pow(lum, 1.1) * 1.0;
float basis = lerp(grau, relief * (0.35 + grau), 0.15) + edge * 0.28 + glut * 0.10;   // realistisch schattiert, gepraegt, gluehende Kanten
basis = lerp(basis, basis * (kachel ? 1.0 : 0.88) * lerp(1.0, klicht, 0.12), 0.5);       // feines Kachelraster, nur angedeutet
if (himmel) g = grau * float3(0.92, 0.95, 1.0) + 0.02 * step(0.5, frac(UV.y * VS.y / 3.0));
else if (hb >= anders) g = basis;
else if (hw < 0.40) g = lerp(grau, relief, 0.7) + glut * 0.4 + edge * 0.3;                                  // Relief wie Pressung
else if (hw < 0.78) g = kachel * grau * klicht * (0.9 + 0.2 * hc) + (1.0 - kachel) * grau * 0.35 + edge * 0.35;   // Kachelmosaik
else g = edge * 1.0 + glut * 0.9 + grau * 0.12;                                                          // nur Konturen
// --- Ziel: punktierte Umrandung, Eckklammern, Linie zum Steckbrief ---
if (Q.x > 0.5) {
    float s0 = SceneTextureLookup(UV, 25, false).r, s1 = SceneTextureLookup(UV + float2(px.x * 2, 0), 25, false).r, s2 = SceneTextureLookup(UV + float2(0, px.y * 2), 25, false).r;
    float rand = (abs(s0 - s1) > 0.5 || abs(s0 - s2) > 0.5) && max(s0, max(s1, s2)) > 6.5 ? 1.0 : 0.0;
    float punkt = step(0.45, frac((UV.x * VS.x + UV.y * VS.y) / 7.0 - T * 2.0));
    g = max(g, rand * punkt * 1.2); if (abs(s0 - 7.0) < 0.5) g += 0.05;
    float2 p = UV * VS, a = RQ.xy * VS, b = RQ.zw * VS; float L = 18.0, w = 1.5;
    float2 da = abs(p - a), db = abs(p - b), dc = abs(p - float2(a.x, b.y)), de = abs(p - float2(b.x, a.y));
    float ecke = 0.0;
    ecke += ((da.x < w && p.y >= a.y && p.y < a.y + L) || (da.y < w && p.x >= a.x && p.x < a.x + L)) ? 1 : 0;
    ecke += ((db.x < w && p.y <= b.y && p.y > b.y - L) || (db.y < w && p.x <= b.x && p.x > b.x - L)) ? 1 : 0;
    ecke += ((dc.x < w && p.y <= b.y && p.y > b.y - L) || (dc.y < w && p.x >= a.x && p.x < a.x + L)) ? 1 : 0;
    ecke += ((de.x < w && p.y >= a.y && p.y < a.y + L) || (de.y < w && p.x <= b.x && p.x > b.x - L)) ? 1 : 0;
    float2 q0 = float2(b.x, a.y), q1 = Q.zw * VS; float2 v = q1 - q0; float tt = saturate(dot(p - q0, v) / max(dot(v, v), 1.0));
    float lin = length(p - (q0 + v * tt)) < 0.8 ? step(0.4, frac(tt * length(v) / 5.0)) : 0.0;
    g = max(g, saturate(ecke) * 1.3 + lin * 0.9);
}
float3 holo = saturate(g) * float3(0.97, 0.99, 1.0);
// (05.12. 14:45) Figur ausnehmen: ihr unsichtbarer Koerper schreibt Custom Depth (Stencil 0) vor dem Hintergrund -> das Hologramm der Figur bleibt unberuehrt
float cdep = SceneTextureLookup(UV, 13, false).r, sdep = SceneTextureLookup(UV, 1, false).r, sfig = SceneTextureLookup(UV, 25, false).r;
float figur = (cdep < sdep - 3.0 && cdep < 1.0e5 && sfig < 0.5) ? 1.0 : 0.0;
holo = lerp(holo, lerp(orig, holo, 0.12), figur);
return lerp(orig, holo, H);
"""


def mpc(p):
    if eal.does_asset_exist(p): return eal.load_asset(p)
    d, n = p.rsplit("/", 1); c = AT.create_asset(n, d, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); v = []
    for i, dv in enumerate(((0, 0, 0, 0), (0.4, 0.4, 0.6, 0.6), (0, 0, 0.7, 0.4))):
        e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "V%d" % i); e.set_editor_property("default_value", unreal.LinearColor(*dv)); v.append(e)
    c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c); return c


try:
    coll = mpc(D + "/MPC_Holo"); p = D + "/M_PP_Holo"
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset("M_PP_Holo", D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    X = lambda c, y: MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -900, y); L = MEL.connect_material_expressions; pn = {}
    sp = X("ScreenPosition", 0); pn["UV"] = sp
    pn["VS"] = X("ViewSize", 60); pn["WP"] = X("WorldPosition", 100)
    for i, st in enumerate((unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0, unreal.SceneTextureId.PPI_SCENE_DEPTH, unreal.SceneTextureId.PPI_WORLD_NORMAL, unreal.SceneTextureId.PPI_CUSTOM_STENCIL, unreal.SceneTextureId.PPI_CUSTOM_DEPTH)):
        e = X("SceneTexture", 200 + 60 * i); e.set_editor_property("scene_texture_id", st); pn["S%d" % i] = e
    cp = X("CollectionParameter", 500); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "V0")
    try: cp.set_editor_property("parameter_id", coll.get_editor_property("vector_parameters")[0].get_editor_property("id"))
    except Exception as e: log("MPC-Id", e)
    pn["MPC"] = cp
    c = X("Custom", -300); c.set_editor_property("code", CODE); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3); I = []
    namen = ["UV", "VS", "WP", "S0", "S1", "S2", "S3", "S4", "MPC"]
    for n_ in namen: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_ in namen:
        aus = "ViewportUV" if n_ == "UV" else ("Color" if n_.startswith("S") else "")
        if not L(pn[n_], aus, c, n_) and not L(pn[n_], "", c, n_): log("nicht verbunden", n_)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    st = MEL.get_statistics(m); log("M_PP_Holo gebaut, Pixel-Instruktionen", st.get_editor_property("num_pixel_shader_instructions"))
except Exception: log("FEHLER", traceback.format_exc())
log("ENDE"); unreal.SystemLibrary.quit_editor()

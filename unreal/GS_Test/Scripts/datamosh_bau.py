# datamosh_bau.py (08.12.): MPC_Datamosh + M_PP_Datamosh bauen (Postprocess nach Tonemapping) für den Datamosh-Modus (Taste Ü) des Kröpcke-Spiels.
# Look wie ein Video, dem die Keyframes fehlen: das Bild wird in Makroblöcken (~16 px bei 1080p) entlang der Bewegung mitgeschleppt,
# in Bewegungsrichtung gestreckt, die Farbe blutet weiter hinterher, ganze Zonen hängen zusammen nach, einzelne Blöcke springen frisch zurück.
# Bewegung je Block aus Szenentiefe + Kamera des letzten Frames (View.ClipToPrevClip, wie TAA) -> funktioniert bei Laufen und Drehen.
# Die Spielfigur (unsichtbarer Körper in Custom Depth, Stencil 0) bleibt fast sauber.
# MPC_Datamosh: V0 = (Anteil 0..1, Zeit s, Frame-dt s, Seed), V1 = (Schleppzeit s, Streckung 0..1, Farbnachlauf, Keyframe-Anteil)
# Bauen: gs2_lauf_datamosh.ps1, dann Content/Spiel/Datamosh/*.uasset nach KroepckeUE kopieren (macht das ps1 selbst).
import unreal, time, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\datamosh_log.txt"; T0 = time.time()
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); D = "/Game/Spiel/Datamosh"
open(LOG, "w").close()


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


CODE = r"""
float4 P0 = MaterialCollection0.Vectors[0], P1 = MaterialCollection0.Vectors[1];
float A = P0.x, T = P0.y, DT = clamp(P0.z, 0.004, 0.1), SEED = P0.w;
float3 orig = SceneTextureLookup(UV, 14, false).rgb;
if (A < 0.001) return orig;
float2 px = 1.0 / VS;
// --- Makrobloecke (~16 px bei 1080p) ---
float bp = max(8.0, round(VS.y / 68.0));
float2 bs = bp * px;
float2 bi = floor(UV / bs);
float2 bc = min((bi + 0.5) * bs, 1.0 - px);
// --- Bewegung des Blocks: Reprojektion in den letzten Frame, in UV/s (zeigt dorthin, woher der Inhalt kommt) ---
float bd = min(SceneTextureLookup(bc, 1, false).r, 2.0e6);
float4 pq = mul(float4(bc.x * 2.0 - 1.0, 1.0 - bc.y * 2.0, ConvertToDeviceZ(bd), 1.0), View.ClipToPrevClip);
float2 puv = float2(pq.x / pq.w * 0.5 + 0.5, 0.5 - pq.y / pq.w * 0.5);
float2 mv = (puv - bc) / DT;
float ml = length(mv);
if (ml > 4.0) { mv *= 4.0 / ml; ml = 4.0; }
// --- Zufall je Block (Takt ~3 Hz, je Block versetzt) und je Zone (5 x 3 Bloecke haengen zusammen) ---
float h0 = frac(sin(dot(bi, float2(12.9898, 78.233)) + SEED) * 43758.5453);
float tq = floor(T * 3.0 + h0 * 4.0);
float h1 = frac(sin(dot(bi, float2(39.346, 11.135)) + tq * 7.31 + SEED) * 24634.6345);
float h2 = frac(sin(dot(bi, float2(73.156, 52.235)) + tq * 3.17 + SEED) * 15731.743);
float2 zi = floor(bi / float2(5.0, 3.0));
float hz = frac(sin(dot(zi, float2(27.619, 57.583)) + floor(T * 1.3 + SEED) * 1.71) * 31415.9265);
float tau = P1.x * (0.85 + 0.3 * h1) * (0.5 + 1.0 * hz);         // (06:30) Zonen bestimmen, Bloecke nur wenig: fliesst statt Schachbrett
if (h2 < P1.w) tau = 0.0;                                  // Block frisch: Rest eines Keyframes
// --- Block entlang der Bewegung verschieben und in Bewegungsrichtung strecken ---
float2 mvp = mv * VS; float mlp = length(mvp);
float2 dir = mlp > 1e-3 ? mvp / mlp : float2(1.0, 0.0);
float2 nrm = float2(-dir.y, dir.x);
float2 rel = (UV - bc) * VS;
float st = lerp(1.0, P1.y, saturate(ml * tau * 8.0));
float2 rel2 = dir * dot(rel, dir) * st + nrm * dot(rel, nrm);
float2 off = mv * tau;
float ol = length(off);
if (ol > 0.18) off *= 0.18 / ol;
float2 u = clamp(bc + rel2 * px + off, px, 1.0 - px);
float3 c = SceneTextureLookup(u, 14, false).rgb;
// --- Schweif: weiter hinten liegende Pixel bluten mit ---
float3 tr = 0;
for (int i = 1; i <= 5; i++) tr += SceneTextureLookup(clamp(u + off * (i * 0.22), px, 1.0 - px), 14, false).rgb;
float3 m = lerp(c, tr / 5.0, 0.3);
// --- Farbe laeuft weiter nach als die Helligkeit (YCoCg) ---
float3 cc = SceneTextureLookup(clamp(u + off * (P1.z - 1.0), px, 1.0 - px), 14, false).rgb;
float Y = dot(m, float3(0.25, 0.5, 0.25));
float Co = dot(cc, float3(0.5, 0.0, -0.5)), Cg = dot(cc, float3(-0.25, 0.5, -0.25));
m = lerp(m, float3(Y + Co - Cg, Y + Cg, Y - Co - Cg), 0.6);
// --- Bloecke leicht flachgerechnet (wie grob komprimiert), manche fast einfarbig ---
float3 bcol = SceneTextureLookup(clamp(bc + off, px, 1.0 - px), 14, false).rgb;
m = lerp(m, bcol, 0.12 + 0.3 * step(0.86, h1));
m = floor(saturate(m) * 48.0 + 0.5) / 48.0;
// --- Spielfigur (unsichtbarer Koerper in Custom Depth, Stencil 0) bleibt fast sauber ---
float cdep = SceneTextureLookup(UV, 13, false).r, sdep = SceneTextureLookup(UV, 1, false).r, sfig = SceneTextureLookup(UV, 25, false).r;
float figur = (cdep < sdep - 3.0 && cdep < 1.0e5 && sfig < 0.5) ? 1.0 : 0.0;
return lerp(orig, m, A * (1.0 - 0.8 * figur));
"""


def mpc(p):
    if eal.does_asset_exist(p): return eal.load_asset(p)
    d, n = p.rsplit("/", 1); c = AT.create_asset(n, d, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); v = []
    for i, dv in enumerate(((0, 0, 0.016, 0), (0.11, 0.22, 1.7, 0.10))):
        e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "V%d" % i); e.set_editor_property("default_value", unreal.LinearColor(*dv)); v.append(e)
    c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c); return c


try:
    coll = mpc(D + "/MPC_Datamosh"); p = D + "/M_PP_Datamosh"
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset("M_PP_Datamosh", D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    X = lambda c, y: MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -900, y); L = MEL.connect_material_expressions; pn = {}
    pn["UV"] = X("ScreenPosition", 0); pn["VS"] = X("ViewSize", 60)
    for i, st in enumerate((unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0, unreal.SceneTextureId.PPI_SCENE_DEPTH, unreal.SceneTextureId.PPI_CUSTOM_DEPTH, unreal.SceneTextureId.PPI_CUSTOM_STENCIL)):
        e = X("SceneTexture", 200 + 60 * i); e.set_editor_property("scene_texture_id", st); pn["S%d" % i] = e
    cp = X("CollectionParameter", 500); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "V0")
    try: cp.set_editor_property("parameter_id", coll.get_editor_property("vector_parameters")[0].get_editor_property("id"))
    except Exception as e: log("MPC-Id", e)
    pn["MPC"] = cp
    c = X("Custom", -300); c.set_editor_property("code", CODE); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3); I = []
    namen = ["UV", "VS", "S0", "S1", "S2", "S3", "MPC"]
    for n_ in namen: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_ in namen:
        aus = "ViewportUV" if n_ == "UV" else ("Color" if n_.startswith("S") else "")
        if not L(pn[n_], aus, c, n_) and not L(pn[n_], "", c, n_): log("nicht verbunden", n_)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    st = MEL.get_statistics(m); log("M_PP_Datamosh gebaut, Pixel-Instruktionen", st.get_editor_property("num_pixel_shader_instructions"))
except Exception: log("FEHLER", traceback.format_exc())
log("ENDE"); unreal.SystemLibrary.quit_editor()

# holo4_bau.py (16.12.2026): Holo-Modus neu nach Lucas Wunsch „zurück zum Punktwolken-Look von damals aus dem Browser“
# (Vorbild screenshots_2026-11-23/grappler_12_schwung_punktwolke.jpg), bläulich leuchtend, digital, ruhig, weite Sicht.
#  - M_PP_Holo4 (nach Tonemapping): Umgebung = NUR leuchtende eckige Punkte auf Blauschwarz. Kein Realbild, keine zufälligen Kästchen,
#    kein Neuwürfeln. Punkte sitzen fest auf den Flächen (2D-Zellen in der Hauptebene der Normalen); 5 versetzte Lagen blenden beim
#    Näherkommen weich ineinander -> kein Aufblitzen. Farbe/Dichte kommen von der Bildstelle des Punkts selbst.
#    Figur (Custom Depth Stencil 0 = Splat-Hülle, Stencil 5 = Mesh/Ausrüstung): plastisch aus Scan-Helligkeit, Licht aus der
#    Hüllen-Normale, Randleuchten und feinen Höhenlinien. Objekt-Rahmen: nur blasse Ecken (Python, höchstens NBOX).
#  - M_GS2H_<Name>: Figuren-Splats im Holo-Modus (gs2_mat.py): Körper bleibt der volle Scan; die freien Quads hinter NN (12-42 Tsd.)
#    werden zur Hälfte Leuchtpunkte auf dem Körper, zur Hälfte Spur: Punkte, die dort stehen bleiben, wo die Figur eben war.
# MPC_Holo4: V0 (Anteil, Zeit, Glitch, Seed)  V1 Ziel-Rechteck  V2 (Ziel aktiv, Typ, Panel-u, Panel-v)
#   V3 Punkte (Zelle px, Radius px, Dichte, Klumpen)  V4 Licht (Grund, Verstärkung, Glühen, Echtfarbe)
#   V5 (Helligkeit in der Ferne, Atmen, Kanten, Grundschimmer)  V6 Figur (Körper, Rand, Höhenlinien, Licht)
#   V7 (Anzahl Rahmen, Figur xyz cm)  V8..V13 Rahmen (u0, v0, u1, v1)  V14..V19 (Deckkraft, -, -, -)
#   V20..V26 Spur: Lage vor k/7 der Lebensdauer minus jetzt (cm xyz, Drehung rad)  V27 (Phase, Stärke, Punkt cm, Verwehen cm)
# Bauen: KroepckeUE/Scripts/effekte/bauen_holo4.sh. VER auch in spiel/holo.py (HOLO4).
import unreal, time, traceback, os, sys, json
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\holo4_log.txt"; T0 = time.time()
sys.path.insert(0, R + r"\Scripts"); sys.dont_write_bytecode = True
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
VER = "v13"
D = "/Game/Spiel/Holo4/" + VER; DG = "/Game/Figuren/_Splat/GS2"; DH = "/Game/Figuren/_Splat/GS2H/" + VER
NAMEN = ("Luca1", "Luca2", "Mo", "Carlos"); NBOX = 6
open(LOG, "w").close()


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


CODE = r"""
struct Hk {
  float h13(float3 p) { p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float4 h44(float3 p) { float4 q = frac(float4(p.xyzx) * float4(0.1031, 0.1030, 0.0973, 0.1099)); q += dot(q, q.wzxy + 33.33); return frac((q.xxyz + q.yzzw) * q.zywx); }
  float vn(float3 p) {
    float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h13(i), h13(i + float3(1, 0, 0)), f.x), lerp(h13(i + float3(0, 1, 0)), h13(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(h13(i + float3(0, 0, 1)), h13(i + float3(1, 0, 1)), f.x), lerp(h13(i + float3(0, 1, 1)), h13(i + float3(1, 1, 1)), f.x), f.y), f.z);
  }
  float3 farbe(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 14), 14, false).rgb; }
  float tiefe(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 1), 1, false).r; }
  float3 norm(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 8), 8, false).rgb; }
  float3 grund(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 5), 5, false).rgb; }
  float ctiefe(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 13), 13, false).r; }
  float stencil(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 25), 25, false).r; }
  float lum(float3 c) { return dot(pow(max(c, 0.0), 2.2), float3(0.2126, 0.7152, 0.0722)); }
  // Blau-Rampe: dunkel = tiefes Blau, hell = eisiges Cyan-Weiß
  float3 blau(float l) { l = saturate(l); return lerp(lerp(float3(0.05, 0.20, 0.62), float3(0.16, 0.56, 1.0), smoothstep(0.0, 0.45, l)), float3(0.46, 0.82, 1.0), smoothstep(0.45, 1.0, l)); }
  // gesättigtes Punkt-Blau der Figuren-Splats (Leuchtpunkte, Spur) im fertigen Bild erkennen
  float key(float3 c) { return saturate((c.b - 1.7 * c.r - 0.24) * 5.0); }
};
Hk k;
float4 HA = MaterialCollection0.Vectors[0], RQ = MaterialCollection0.Vectors[1], Q = MaterialCollection0.Vectors[2];
float4 PZ = MaterialCollection0.Vectors[3], LK = MaterialCollection0.Vectors[4], FE = MaterialCollection0.Vectors[5];
float4 FG = MaterialCollection0.Vectors[6], NR = MaterialCollection0.Vectors[7];
float H = HA.x, T = HA.y, G = HA.z;
float3 orig = k.farbe(UV);
if (H < 0.001) return orig;
float2 VO = GetSceneTextureViewSize(14).xy;                                   // echte Bildgröße; der Knoten ViewSize liefert die kleinere Render-Größe (60 %)
float2 px = 1.0 / VO, pp = UV * VO;
// ---- seltener, kleiner Glitch: wenige Streifen rücken seitlich ----
float2 uv = UV;
if (G > 0.001) {
  float tq = floor(T * 9.0), sl = floor(UV.y * 34.0);
  float hs = frac(sin(sl * 12.9898 + tq * 78.233) * 43758.5453);
  if (hs < 0.16 * G) uv.x += (frac(sin(sl * 3.7 + tq) * 9187.3) - 0.5) * 0.05 * G;
  uv = clamp(uv, px, 1.0 - px);
}
float2 RS = View.ViewSizeAndInvSize.xy, rt = 1.0 / RS;                        // Render-Auflösung (kleiner als das Bild): Tiefe auf Texelmitte rasten
float2 uc = clamp((floor(uv * RS) + 0.5) * rt, rt, 1.0 - rt);
float sd = k.tiefe(uc), cd = k.ctiefe(uc), st = k.stencil(uc);
bool huelle = cd < sd - 3.0 && cd < 1.0e5 && st < 0.5;                        // Splat-Figur
bool teil = abs(st - 5.0) < 1.5 && cd < 1.0e5 && cd < sd + 6.0 + sd * 0.004;  // Mesh-Figur, Ausrüstung (5), NPCs und Tauben (6), in NOON Unsichtbares (4, rot)
// Strahlen mit Tiefe 1 exakt aus der Projektion. NICHT aus CameraVector/ddx: der kommt bei 60 % Render-Auflösung gerastert an (Karomuster, Streifen).
float2 pm = float2(View.ViewToClip[0][0], View.ViewToClip[1][1]), zit = float2(View.ViewToClip[2][0], View.ViewToClip[2][1]);   // zit = TSR-Versatz dieses Bildes
float2 nd = float2(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0) / pm, nc = (float2(uc.x * 2.0 - 1.0, 1.0 - uc.y * 2.0) - zit) / pm;
float3 VF = View.ViewForward, VR = View.ViewRight, VU = View.ViewUp;
float3 r1 = VF + VR * nd.x + VU * nd.y, rc = VF + VR * nc.x + VU * nc.y;      // Bildpixel (ruhig) / Texel der Tiefe (mit Versatz)
float cosv = 1.0 / length(r1); float3 rd = r1 * cosv;
float2 pw = 2.0 / (pm * VO); float3 rx = VR * pw.x, ry = -VU * pw.y;          // Schritt je Bildpixel
float3 res = float3(0.0010, 0.0026, 0.0080);
// Spurpunkte nur im Umkreis der Figur erkennen (sonst leuchten blaue Schilder mit)
float nah = smoothstep(460.0, 300.0, length(cross(NR.yzw + float3(0, 0, 90) - CP, rd)));

if (huelle || teil) {
  // ================= Figur: Scan-Helligkeit + Form aus der Tiefe =================
  float z = cd; float2 s2t = rt * 2.0; float2 so = 2.0 * rt * VO;                 // Nachbarn 2 Texel weiter, so = in Bildpixeln
  float zl = k.ctiefe(uc - float2(s2t.x, 0)), zr = k.ctiefe(uc + float2(s2t.x, 0)), zu = k.ctiefe(uc - float2(0, s2t.y)), zd = k.ctiefe(uc + float2(0, s2t.y));
  float3 p0 = rc * z;
  float3 dx = abs(zr - z) < abs(zl - z) ? (rc + rx * so.x) * zr - p0 : p0 - (rc - rx * so.x) * zl;
  float3 dy = abs(zd - z) < abs(zu - z) ? (rc + ry * so.y) * zd - p0 : p0 - (rc - ry * so.y) * zu;
  if (abs(zr - zl) < 6.0) dx = ((rc + rx * so.x) * zr - (rc - rx * so.x) * zl) * 0.5;
  if (abs(zd - zu) < 6.0) dy = ((rc + ry * so.y) * zd - (rc - ry * so.y) * zu) * 0.5;
  float3 n = cross(dx, dy); float nl = length(n); n = nl > 1.0e-6 ? n / nl : -rd; if (dot(n, rd) > 0.0) n = -n;
  float3 pe = r1 * (dot(p0, n) / min(dot(r1, n), -0.08)); if (abs(pe.z - p0.z) > 3.0) pe = p0;      // Pixelstrahl auf die Texelebene -> glatte Linien
  float vorn = saturate(dot(n, -rd));
  float3 L = normalize(-View.ViewForward * 0.55 - View.ViewRight * 0.60 + View.ViewUp * 0.65);
  float licht = saturate(dot(n, L)), gegen = saturate(dot(n, normalize(View.ViewRight * 0.9 + View.ViewUp * 0.2)));
  float3 c0 = k.farbe(uv); float ky = k.key(c0); float l0 = k.lum(c0);
  // Scan-Details (Falten, Nähte, Gesicht) gegen die Umgebung anheben
  float lm = 0.25 * (k.lum(k.farbe(uv + float2(px.x * 5.0, 0))) + k.lum(k.farbe(uv - float2(px.x * 5.0, 0))) + k.lum(k.farbe(uv + float2(0, px.y * 5.0))) + k.lum(k.farbe(uv - float2(0, px.y * 5.0))));
  float ton = pow(saturate(l0), 0.5);
  float det = clamp((ton - pow(saturate(lm), 0.5)) * 2.2, -0.30, 0.35) * (1.0 - ky);
  float hell = saturate((0.16 + 0.85 * ton + det) * (0.30 + FG.w * licht + 0.28 * gegen));
  float fein = saturate(3.0 / max(so.x * pw.x * z, 0.01));                      // ab ~2 Texel > 3 cm (kleine Körper weit weg) sind Form und Kanten nur Rauschen
  float rand = pow(1.0 - vorn, 2.6) * fein;
  // Höhenlinien alle 3 cm ab Fuß: zeigen die Wölbung; blenden aus, wenn sie enger als ~4 px würden
  float hz = CP.z + pe.z - NR.w, sp = 3.0, fw = max(length(float2(dx.z / so.x, dy.z / so.y)), 1.0e-4);
  float lin = saturate(1.1 - abs(frac(hz / sp) - 0.5) * sp / fw) * smoothstep(3.0, 7.0, sp / fw);
  float puls = exp(-pow((frac(hz / 260.0 - T * 0.11) - 0.5) * 22.0, 2.0));    // sehr langsame Lichtwelle nach oben
  float kante = saturate((max(abs(zr + zl - 2.0 * z), abs(zu + zd - 2.0 * z)) - 4.0) / 14.0) * lerp(0.25, 1.0, fein);
  res = k.blau(hell) * hell * hell * FG.x + float3(0.006, 0.020, 0.055);
  res += float3(0.18, 0.62, 1.0) * rand * FG.y;
  res += float3(0.14, 0.50, 0.95) * (lin * FG.z * (0.35 + 0.65 * licht) + puls * 0.10 + kante * 0.35);
  res += k.blau(0.55 + 0.45 * ton) * ky * (0.35 + 0.75 * licht + 0.5 * rand);  // Leuchtpunkte der Splats
  // NPCs, Tauben, Drohnen außerhalb des Nahkreises erst nach dem Scan (die eigene Figur steht immer im Nahkreis)
  float4 SK = MaterialCollection0.Vectors[33]; float3 pm2 = (CP + p0) * 0.01; float sicht = saturate((1.15 - distance(pm2, NR.yzw * 0.01) / SK.x) * 4.0), front = 0.0;
  [loop] for (int si = 31; si < 33; si++) {
    float4 S = MaterialCollection0.Vectors[si]; float ds = distance(pm2, S.xyz), f = S.w - ds / SK.w;
    if (f >= 0.0) { float re = 1.0 - smoothstep(125.0, 150.0, ds); sicht = max(sicht, re * (1.0 - smoothstep(SK.z - 2.5, SK.z, f))); front = max(front, re * exp(-f * 5.0)); }
  }
  if (teil && st < 4.5) { float l4 = dot(res, float3(0.15, 0.45, 0.50)); res = lerp(float3(0.85, 0.04, 0.03), float3(1.15, 0.42, 0.34), smoothstep(0.15, 0.95, l4)) * l4 * 1.25; }
  res = lerp(float3(0.0010, 0.0026, 0.0080), res * (1.0 + 1.2 * front), sicht);
} else {
  // ================= Umgebung: echte 3D-Punkte (M_HoloPunkt) liegen schon im Bild; hier nur ein Hauch der Flächen =================
  // Punkte sind reines Blau (b >> r). b - r lässt sie stehen und nimmt Glasscheiben, Funken und Lampen heraus; dann Farbe nach Helligkeit
  float3 pk = pow(max(k.farbe(uv), 0.0), 2.2); float pv = max(pk.b - 1.05 * pk.r - 0.012, 0.0);
  pv *= 1.0 - smoothstep(0.50, 0.68, pk.g / max(pk.b, 1.0e-4)) * (1.0 - smoothstep(0.10, 0.35, pk.b));      // matte, hellblaue Glasscheiben weg
  res += lerp(float3(0.05, 0.24, 0.80), float3(0.40, 0.80, 1.05), smoothstep(0.04, 0.62, pv)) * pv * LK.y;
  if (sd < 1.0e6) {
    float e0 = k.tiefe(uc - float2(rt.x, 0)), e1 = k.tiefe(uc + float2(rt.x, 0)), e2 = k.tiefe(uc - float2(0, rt.y)), e3 = k.tiefe(uc + float2(0, rt.y));
    float kante = saturate((abs(e0 + e1 - 2.0 * sd) + abs(e2 + e3 - 2.0 * sd)) / (sd * 0.03) - 0.4);
    float fern = lerp(1.0, FE.x, smoothstep(800.0, 14000.0, sd));
    res += float3(0.02, 0.085, 0.24) * (FE.w + kante * 0.10 * FE.z) * fern;
  }
  // Rot: was in NOON unsichtbar ist und nur die Ausrüstung zeigt (Dachkapseln). mag = rote und blaue Punkte übereinander
  float mag = max(min(pk.r, pk.b) - 1.5 * pk.g, 0.0), rv = max(pk.r - 1.45 * max(pk.g, pk.b), 0.0) * (1.0 - smoothstep(0.17, 0.29, pk.g / max(pk.r, 1.0e-4))) + mag;      // Hautfarbe am weichen Rand der Figur ist kein Rot
  res += lerp(float3(0.75, 0.035, 0.03), float3(1.10, 0.30, 0.24), smoothstep(0.04, 0.55, rv)) * rv * LK.y;
  // Spur der Figur: ihre Punkte liegen schon im Bild (gesättigtes Blau)
  float3 c0 = k.farbe(uv); float3 gf = k.grund(uc); float ky = k.key(c0) * nah * 0.0;
  res = lerp(res, k.blau(0.35 + 0.5 * c0.g) * (0.35 + 0.9 * c0.b), ky);
}
// ---- Objekt-Rahmen: nur blasse Ecken ----
float ra = 0.0; int nr = min((int)NR.x, 6);
[loop] for (int b = 0; b < nr; b++) {
  float4 r = MaterialCollection0.Vectors[8 + b] * VO.xyxy; float da = MaterialCollection0.Vectors[14 + b].x;
  if (r.z <= r.x || da < 0.004) continue;
  float len = clamp(min(r.z - r.x, r.w - r.y) * 0.16, 5.0, 14.0);
  float2 a0 = abs(pp - r.xy), a1 = abs(pp - r.zw); float2 e = min(a0, a1);
  bool drin = all(pp >= r.xy - 0.6) && all(pp <= r.zw + 0.6);
  if (drin && ((e.x < 0.6 && e.y < len) || (e.y < 0.6 && e.x < len))) ra = max(ra, da);
}
res += float3(0.30, 0.66, 1.0) * ra;
res = res / (1.0 + 0.12 * res);
float2 vq = UV - 0.5; res *= lerp(1.0, smoothstep(1.05, 0.35, length(vq) * 1.2), 0.35);
res = pow(max(res, 0.0), 1.0 / 2.2);
// ---- anvisiertes Objekt: punktierte Umrandung, Eckklammern, Linie zum Steckbrief (ruhig, blau) ----
if (Q.x > 0.5) {
    float3 cy = float3(0.45, 0.80, 1.0);
    float s0 = k.stencil(UV), s1 = k.stencil(UV + float2(px.x * 2, 0)), s3 = k.stencil(UV + float2(0, px.y * 2));
    float rz = (abs(s0 - s1) > 0.5 || abs(s0 - s3) > 0.5) && max(s0, max(s1, s3)) > 6.5 ? 1.0 : 0.0;
    res = max(res, cy * rz * step(0.45, frac((pp.x + pp.y) / 7.0)) * 0.75);
    float2 a = RQ.xy * VO, b = RQ.zw * VO; float LL = 16.0;
    float2 ea = abs(pp - a), eb = abs(pp - b), e = min(ea, eb);
    bool drin = all(pp >= a - 0.8) && all(pp <= b + 0.8);
    if (drin && ((e.x < 0.8 && e.y < LL) || (e.y < 0.8 && e.x < LL))) res = max(res, cy * 0.8);
    float2 q0 = float2(b.x, a.y), q1 = Q.zw * VO; float2 v = q1 - q0; float tt = saturate(dot(pp - q0, v) / max(dot(v, v), 1.0));
    if (length(pp - (q0 + v * tt)) < 0.8 && frac(tt * length(v) / 5.0) > 0.4) res = max(res, cy * 0.5);
}
return lerp(orig, res, H);
"""

VORGABE = [(0, 0, 0, 0), (0.4, 0.4, 0.6, 0.6), (0, 0, 0.7, 0.4), (5.0, 0.85, 1.0, 0.75), (0.22, 1.25, 0.16, 0.10), (0.50, 0.05, 0.8, 0.05), (1.5, 0.75, 0.35, 0.95),
           (0, 0, 0, 0)] + [(1, 1, 0, 0)] * NBOX + [(0, 0, 0, 0)] * NBOX + [(0, 0, 0, 0)] * 7 + [(0, 0, 0.8, 16.0)] + [(0.75, 0.7, 0.22, 0.10), (6.0, 0.8, 0.05, 1.2), (1.6, 0.5, 35000.0, 4.0), (0, 0, 0, 999.0), (0, 0, 0, 999.0), (9.0, 0.02, 10.0, 42.0), (0, 0.35, 3.0, 0)]


def mpc_bau(p, werte):
    c = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(p.rsplit("/", 1)[1], p.rsplit("/", 1)[0], unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    v = []
    for i, dv in enumerate(werte):
        e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "V%d" % i); e.set_editor_property("default_value", unreal.LinearColor(*dv)); v.append(e)
    c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c); log("MPC", p, len(v)); return c


def custom(X, code, typ, pn, namen):
    c = X("Custom"); c.set_editor_property("code", code); c.set_editor_property("output_type", typ); I = []
    for n_ in namen: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_ in namen:
        aus = "ViewportUV" if n_ == "UV" else ("Color" if n_ in ("S0", "S1", "S2", "S3", "S4", "S5") else "")
        if not MEL.connect_material_expressions(pn[n_], aus, c, n_) and not MEL.connect_material_expressions(pn[n_], "", c, n_): log("FEHLER nicht verbunden", n_)
    return c


def pp_bau(coll):
    name = "M_PP_Holo4"; p = D + "/" + name
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    y = [0]
    def X(c): y[0] += 60; return MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -900, y[0])
    pn = {"UV": X("ScreenPosition"), "VS": X("ViewSize"), "CP": X("CameraPositionWS")}; st = unreal.SceneTextureId
    for kn, sid in (("S0", st.PPI_POST_PROCESS_INPUT0), ("S1", st.PPI_SCENE_DEPTH), ("S2", st.PPI_CUSTOM_DEPTH), ("S3", st.PPI_CUSTOM_STENCIL), ("S4", st.PPI_WORLD_NORMAL), ("S5", st.PPI_BASE_COLOR)):
        e = X("SceneTexture"); e.set_editor_property("scene_texture_id", sid); pn[kn] = e
    cp = X("CollectionParameter"); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "V0"); pn["MPC"] = cp
    c = custom(X, CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3, pn, list(pn))
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    log(name, "gebaut, Pixel-Instruktionen", MEL.get_statistics(m).get_editor_property("num_pixel_shader_instructions"))


# ---------------- Figuren-Splats im Holo-Modus ----------------
HF_WPO = r"""
if (art > 0) {
    float ps = art == 1 ? 0.13 + 0.17 * hz3 : TP.z * (0.45 + 0.75 * hz3);      // halbe Kantenlänge cm
    float u = 0.0;
    if (art == 2) {                                                            // Spur: bleibt stehen, wo die Figur vor u·Lebensdauer war
        u = frac(TP.x + hz2 * 7.31 + hz1);
        float4 H8[8] = { float4(0, 0, 0, 0), T1, T2, T3, T4, T5, T6, T7 };
        float x = u * 7.0; int i0 = min((int)x, 6); float4 s = lerp(H8[i0], H8[i0 + 1], x - i0);
        float ws = length(s.xyz);
        if (TP.y < 0.02 || hz3 > TP.y * (1.0 - u * 0.85) * smoothstep(8.0, 40.0, ws)) return Ow - Dw;     // steht die Figur, gibt es keine Spur; hinten dünnt sie aus
        float3 rel = ctr - Ow; float cs = cos(s.w), sn = sin(s.w);
        rel = float3(cs * rel.x - sn * rel.y, sn * rel.x + cs * rel.y, rel.z);
        float3 wi = float3(sin(hz1 * 43.0 + u * 2.6), cos(hz2 * 39.0 + u * 2.2), sin(hz3 * 41.0 + u * 1.9) + 0.35);
        ctr = Ow + rel + s.xyz + wi * TP.w * u * (0.35 + hz2);
        ps *= 1.0 - 0.55 * u;
    }
    float vz = dot(ctr, Fw); if (vz < (art == 2 ? 110.0 : 8.0)) return Ow - Dw;                           // nichts direkt vor der Linse
    ps = max(ps, 0.00055 * vz);                                                // nie kleiner als etwa ein Pixel (sonst Flimmern)
    float2 q = UV0 * 2 - 1; return ctr + q.x * ps * Rw + q.y * ps * Uw - Dw;
}
"""
HF_FARBE = r"""
if (art > 0) { float lu = saturate(dot(res, float3(0.30, 0.59, 0.11))); return float4(float3(0.0, 0.22 + 0.42 * lu, 1.15) * (0.75 + 0.55 * lu), art == 1 ? -1.0 : -2.0); }
"""
HF_PIX = r"""
if (V.a < -0.5) return V.rgb;
return pow(max(V.rgb, 0.0001), GA) * MaterialCollection0.Vectors[192].z * MaterialCollection0.Vectors[193].rgb;
"""
HF_OPA = r"""
float2 c = UV0 * 2 - 1; float r = dot(c, c); float hinter = PD - CD.r;
if (V.a < -0.5) return step(max(abs(c.x), abs(c.y)), 0.98) * (1.0 - saturate((hinter - (V.a > -1.5 ? 4.0 : 1.0)) / 2.0));      // Punkte der Rückseite nicht durchscheinen lassen
return (r > 1 ? 0.0 : saturate(V.a) * exp(-0.5 * KS * KS * r)) * (1.0 - saturate((hinter - MaterialCollection0.Vectors[192].w) / 3.0));
"""


def hf_code(GM):
    w0 = GM.GEM.replace("%s", "return Ow - Dw;"); f0 = GM.GEM.replace("%s", "return float4(0, 0, 0, 0);")
    assert GM.WPO.startswith(w0) and GM.FARBE.startswith(f0), "gs2_mat: WPO/FARBE beginnen nicht mit GEM"
    a1 = "if (slot >= (int)round(NN) || fi < 0) %s\nint si = (int)round(fi);"; a2 = "bool GL = H > 0.01"; a3 = "if (H > 0.01) {\n    if (GL)"
    for a, s in ((a1, GM.GEM), (a2, GM.GEM), (a3, GM.FARBE)): assert s.count(a) == 1, "Anker fehlt/mehrfach: " + a
    g = GM.GEM.replace(a1, "int art = 0; int nsp = (int)round(NN);\nif (slot >= nsp) { art = 1 + (slot & 1); fi = (float)(((uint)slot * 7919u) % (uint)nsp); }       // freie Quads: 1 = Leuchtpunkt, 2 = Spur\nif (fi < 0) %s\nint si = (int)round(fi);")
    g = g.replace("int id = (int)round(D2.z)", "if (art > 0 && (D0.w < 0.25 || D0.w > 1.5)) %s\nint id = (int)round(D2.z)")      # Lider und fast durchsichtige Splats nicht als Punkt
    assert g.count("D0.w < 0.25") == 1
    wr, fr = GM.WPO[len(w0):], GM.FARBE[len(f0):]
    return g.replace("%s", "return Ow - Dw;") + HF_WPO + wr, g.replace("%s", "return float4(0, 0, 0, 0);") + fr.replace(a3, HF_FARBE + a3)


def hf_bau(GM, N, coll, h4, td, to, tl, nn, zr):
    WPO, FARBE = hf_code(GM); n = "M_GS2H_" + N; p = DH + "/" + n
    if len(coll.get_editor_property("vector_parameters")) < 195:
        WPO, FARBE = [x.replace("MaterialCollection0.Vectors[194]", "float4(0.0, 0.0, 1.0, 0.0)") for x in (WPO, FARBE)]; log(n, "MPC ohne B194")
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, DH, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    for k_, v in (("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT), ("shading_model", unreal.MaterialShadingModel.MSM_UNLIT), ("two_sided", True), ("enable_responsive_aa", True)):
        m.set_editor_property(k_, v)
    src = eal.load_asset(DG + "/M_GS2_" + N)
    for k_ in ("translucency_pass", "allow_translucent_custom_depth_writes", "used_with_static_lighting"):
        try: m.set_editor_property(k_, src.get_editor_property(k_))
        except Exception: pass
    y = [0]; E = unreal; L = MEL.connect_material_expressions; pn = {}
    def X(c): y[0] += 60; return MEL.create_material_expression(m, getattr(E, "MaterialExpression" + c), -1400, y[0])
    def sp(n_, v): e = X("ScalarParameter"); e.set_editor_property("parameter_name", n_); e.set_editor_property("default_value", v); return e
    TS = E.MaterialVectorCoordTransformSource
    for n_, s_, v in (("Xw", TS.TRANSFORMSOURCE_LOCAL, (1, 0, 0)), ("Yw", TS.TRANSFORMSOURCE_LOCAL, (0, 1, 0)), ("Zw", TS.TRANSFORMSOURCE_LOCAL, (0, 0, 1)),
                      ("Rw", TS.TRANSFORMSOURCE_VIEW, (1, 0, 0)), ("Uw", TS.TRANSFORMSOURCE_VIEW, (0, 1, 0)), ("Fw", TS.TRANSFORMSOURCE_VIEW, (0, 0, 1))):
        c = X("Constant3Vector"); c.set_editor_property("constant", E.LinearColor(v[0], v[1], v[2], 0)); t = X("Transform")
        t.set_editor_property("transform_source_type", s_); t.set_editor_property("transform_type", E.MaterialVectorCoordTransform.TRANSFORM_WORLD); L(c, "", t, ""); pn[n_] = t
    cam = X("CameraPositionWS"); wp = X("WorldPosition"); wp.set_editor_property("world_position_shader_offset", E.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    c0 = X("Constant3Vector"); tp = X("TransformPosition"); tp.set_editor_property("transform_source_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    tp.set_editor_property("transform_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); L(c0, "", tp, "")
    for n_, s_ in (("Dw", wp), ("Ow", tp)): e = X("Subtract"); L(s_, "", e, "A"); L(cam, "", e, "B"); pn[n_] = e
    for i in (0, 1): e = X("TextureCoordinate"); e.set_editor_property("coordinate_index", i); pn["UV%d" % i] = e
    for n_, t in (("TD", td), ("TO", to), ("TL", tl)):
        e = X("TextureObjectParameter"); e.set_editor_property("parameter_name", n_); e.set_editor_property("texture", t); e.set_editor_property("sampler_type", E.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); pn[n_] = e
    for n_, v in (("ZR", zr), ("NN", nn), ("KS", 3.0), ("PX", 0.0006)): pn[n_] = sp(n_, v)
    cp = X("CollectionParameter"); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "B000"); pn["MPC"] = cp
    for i in range(8):                                        # Spur: V20..V26 = T1..T7, V27 = TP
        e = X("CollectionParameter"); e.set_editor_property("collection", h4); e.set_editor_property("parameter_name", "V%d" % (20 + i)); pn["T%d" % (i + 1) if i < 7 else "TP"] = e
    G = ["UV1", "TO", "TD", "ZR", "NN", "Xw", "Yw", "Zw", "Ow", "MPC"]; T = E.CustomMaterialOutputType; P = E.MaterialProperty
    vi = X("VertexInterpolator"); L(custom(X, FARBE, T.CMOT_FLOAT4, pn, G + ["TL"]), "", vi, ""); pn["V"] = vi
    cd = X("SceneTexture"); cd.set_editor_property("scene_texture_id", E.SceneTextureId.PPI_CUSTOM_DEPTH); pn["CD"] = cd; pn["PD"] = X("PixelDepth"); pn["GA"] = sp("Gamma", 1.0)
    fa = custom(X, HF_PIX, T.CMOT_FLOAT3, pn, ["V", "GA", "MPC"])
    ea = X("EyeAdaptationInverse"); c1 = X("Constant"); c1.set_editor_property("r", 1.0)
    en = MEL.get_material_expression_input_names(ea); L(fa, "", ea, en[0]); L(c1, "", ea, en[1])
    MEL.connect_material_property(ea, "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(custom(X, HF_OPA, T.CMOT_FLOAT1, pn, ["V", "UV0", "KS", "PD", "CD", "MPC"]), "", P.MP_OPACITY)
    MEL.connect_material_property(custom(X, WPO, T.CMOT_FLOAT3, pn, G + ["UV0", "Dw", "Rw", "Uw", "Fw", "KS", "PX"] + ["T%d" % i for i in range(1, 8)] + ["TP"]), "", P.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    log(n, "gebaut, Vertex-Instruktionen", MEL.get_statistics(m).get_editor_property("num_vertex_shader_instructions"))


try:
    h4 = mpc_bau(D + "/MPC_Holo4", VORGABE); pp_bau(h4)
    import holo5_punkte as HP
    HP.daten(log, os.environ.get("HOLO_DATEN_NEU") == "1"); HP.leer(custom, D, h4, log); HP.koerper(custom, D, h4, log); HP.glas_weg(D, log); HP.drohne_rot(D, log)
    TP = unreal.MaterialTranslucencyPass; pm = HP.mat(custom, "M_HoloPunkt", D, h4, log, TP.MTP_AFTER_DOF); HP.mat(custom, "M_HoloPunktSpaet", D, h4, log, TP.MTP_AFTER_MOTION_BLUR)
    HP.level(D, pm, log)
    import gs2_mat as GM
    tl = eal.load_asset(DG + "/T_GS2_LUT")
    for N in NAMEN:
        try:
            J = json.load(open(R + r"\Import\GS2_%s.json" % N))
            hf_bau(GM, N, eal.load_asset(DG + "/MPC_GS2_" + N), h4, eal.load_asset(DG + "/T_GS2_%s_D" % N), eal.load_asset(DG + "/T_GS2_%s_O" % N), tl, J["n"], J["zr"])
        except Exception: log("FEHLER Figur", N, traceback.format_exc())
except Exception: log("FEHLER", traceback.format_exc())
log("ENDE"); unreal.SystemLibrary.quit_editor()

# effekte_bau.py (14.12.2026): Punktwolken-Effekte des Kröpcke-Spiels (Lucas Wünsche 14.12.), gebaut im Hilfsprojekt GS_Test.
#  - M_PP_Holo2 (nach Tonemapping): Hologramm-/Code-Ansicht (Taste Ö) wie die alte Browser-Punktwolke: sehr dunkel, bläulich,
#    VIELE KLEINE dichte Punkte (1-2 px, bildschirmfein, kleben an der Welt), Helligkeitsrauschen je Punkt (0.45 + 0.8·h²·1.6),
#    Sättigung 0.32, Gamma 1.3, leichte Farbverschiebung je Punkt, Flackern; Glitch-Stöße (Streifen, Realbild-Lecks, Risse, grobe Punkte);
#    Anvisieren (Custom Stencil 7) wie bisher. Ersetzt M_PP_Holo (spiel/holo.py nimmt M_PP_Holo2, wenn vorhanden).
#  - M_PP_Enthuellen (nach Tonemapping): Brille aufsetzen -> eine Front R(t) läuft vom Betrachter durch alles Sichtbare:
#    dahinter dunkel/leer (spärliche Punkte), an der Front ein Scan-Ring, dahinter ein Band feiner weißer Punktwolke, danach das echte Bild.
# MPC_Effekte (alle Werte als Custom-Eingänge, kein MaterialCollectionN-Index):
#   V0 Enthüllen (R m, Band m, Anteil, Zeit)       V1 (Ringbreite m, Himmel 0..1, Dunkel, Dichte vor der Front)
#   V2 Punkte (Zelle px, Radius px, Dichte, Kanten) V3 Holo-Ton (Grundhelligkeit, Belichtung, Sättigung, Gamma)
#   V4 Holo-Rauschen (lo, amp, Flacker-Hz, Flacker-Anteil)  V5 Enthüllen-Ton (Punkt-Hell, Ring-Hell, Bild ab Bandanteil, -)
#   V6 Drohnen-Punkte (Helligkeit, Zelle px, Radius px, Ausfall 0..1)   V7 Brillen-Glitch (Stärke, Zeit, Seed, Block-Anteil)
# v2 (14.12. später, Luca: verschlissene Brille): M_DrohnePunkte (Drohnen flackern als feine bläuliche Punktwolke durch die Illusion)
#   und Brillen-Glitch in M_PP_Enthuellen (Streifen, RGB-Versatz, Blöcke werden zur dunklen Punktwolke, Risse).
# MPC_Holo (bestehend, /Game/Spiel/Holo): V0 (Anteil, Zeit, Glitch, Seed), V1 Ziel-Rechteck, V2 (aktiv, Typ, Panel-u, Panel-v)
# Versionsordner: geladene Pakete sperrt ein laufender Editor/-game -> jeder neue Stand in /Game/Spiel/Effekte/<VER> (VER auch in spiel/holo.py, spiel/scan.py)
# v3 (14.12. nachts, Lucas Referenz holo_tracking_referenz.mp4 + „Hitboxen“): M_PP_Holo3 mit eigener MPC_Holo3 (nur EINE Sammlung ->
#   MaterialCollection0): weiße Tracking-Kästchen auf texturierten Flächen (6-40 px, neu gewürfelt alle paar Bilder), Hitboxen aus
#   Python (bis 40 Rechtecke: Figuren-Glieder an Knochen, Figuren, Drohnen, Kiosk, Türen ...), lange dünne Verbindungslinien,
#   winzige Monospace-Beschriftungen ((loop (format t "~%%")) und laufende Zahlen, 3x5-Pixelschrift im Shader), versetzte Bildkacheln
#   (Datamosh), ausgebrannte weiße Flächen; darunter die dunkelblaue feine Punktwolke.
# MPC_Holo3: V0 (Anteil, Zeit, Glitch, Seed)  V1 Ziel-Rechteck  V2 (Ziel aktiv, Typ, Panel-u, Panel-v)  V3 Punkte (Zelle px, Radius px, Dichte, Kanten)
#   V4 Ton (Grund, Belichtung, Sättigung, Gamma)  V5 Rauschen (lo, amp, Hz, Flackern)  V6 Tracking (Dichte, Weißflächen, Kacheln, Linien)
#   V7 (Anzahl Rechtecke, -, -, -)  V8..V47 Rechtecke (u0, v0, u1, v1; u1 < u0 = leer)
# Bauen: KroepckeUE/Scripts/effekte/bauen.sh (startet GS_Test unbeaufsichtigt und kopiert nach KroepckeUE).
import unreal, time, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\effekte_log.txt"; T0 = time.time()
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
VER = "v7"
D = "/Game/Spiel/Effekte/" + VER
open(LOG, "w").close()


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


# Vorgaben (die Laufzeit überschreibt sie; hier nur, damit das Material ohne Python vernünftig aussieht)
VORGABE = [(0, 0, 0, 0), (0.6, 0, 1, 0.12), (2.6, 0.62, 1.0, 0.10), (0.035, 1.7, 0.32, 1.3), (0.45, 0.8, 7.0, 0.35), (1.0, 1.6, 0.45, 0),
           (2.0, 2.2, 0.65, 0.0), (0, 0, 0, 0.35)]

PK = r"""
struct Pk {
  float h13(float3 p) { p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float3 h33(float3 p) { p = frac(p * float3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return frac((p.xxy + p.yxx) * p.zyx); }
  float vn(float3 p) {
    float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h13(i), h13(i + float3(1, 0, 0)), f.x), lerp(h13(i + float3(0, 1, 0)), h13(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(h13(i + float3(0, 0, 1)), h13(i + float3(1, 0, 1)), f.x), lerp(h13(i + float3(0, 1, 1)), h13(i + float3(1, 1, 1)), f.x), f.y), f.z);
  }
  // eine Punktstufe: je Weltzelle (C cm) ein Punkt, versetzt; Abstand quer zum Blick in Pixeln -> harte kleine Pixelpunkte
  float lev(float3 P, float3 rd, float C, float mpp, float rpx, float keep, out float hc) {
    float3 ci = floor(P / C);
    float3 cc = (ci + 0.5 + (h33(ci + 17.0) - 0.5) * 0.92) * C;
    float3 v = cc - P; v -= rd * dot(v, rd);
    float dpx = length(v) / mpp;
    hc = h13(ci * 1.31 + 5.7);
    float sz = 0.75 + 0.6 * frac(hc * 37.1);
    float an = step(1.0 - keep, frac(hc * 11.3 + 0.17));
    return saturate((rpx * sz - dpx) * 1.6 + 0.5) * an;
  }
  // bildschirmfeine Punktwolke: Zelle ~Z px, Stufen 0,5 mm·2^n kleben an der Welt; zwischen zwei Stufen tauschen einzelne Punkte (kein Dimmen)
  // Raster gegen die Weltachsen gedreht (keine Spalten an Fassaden/Boden); ma = Flächen-Meter je Pixel (schräge Flächen -> größere Zellen)
  float punkte2(float3 P0, float3 rd0, float t, float pa, float ma, float Z, float rpx, float dichte, out float hp) {
    const float3x3 R = float3x3(0.907776, 0.014841, 0.419193, 0.212550, 0.845291, -0.490210, -0.361615, 0.534100, 0.764180);
    float3 P = mul(R, P0), rd = mul(R, rd0);
    float mpp = max(pa * t, 1.0e-4);
    float lg = log2(max(max(ma, mpp) * Z, 0.05) / 0.05); float l0 = floor(lg); float fr = lg - l0;
    float C0 = 0.05 * exp2(l0);
    float h0, h1;
    float a0 = lev(P, rd, C0, mpp, rpx, dichte * (1.0 - fr), h0);
    float a1 = lev(P, rd, C0 * 2.0, mpp, rpx, dichte * fr, h1);
    hp = a0 >= a1 ? h0 : h1;
    return max(a0, a1);
  }
  float punkte(float3 P, float3 rd, float t, float pa, float Z, float rpx, float dichte, out float hp) { return punkte2(P, rd, t, pa, pa * t, Z, rpx, dichte, hp); }
  // Flächen-Pixelmaß aus der rekonstruierten Weltposition, an Tiefenkanten begrenzt
  float flaeche(float3 P, float pa, float t) { float m = sqrt(length(cross(ddx(P), ddy(P)))); return clamp(m, pa * t, pa * t * 5.0); }
  float3 farbe(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 14), 14, false).rgb; }
  float tiefe(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 1), 1, false).r; }
  float ctiefe(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 13), 13, false).r; }
  float stencil(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 25), 25, false).r; }
};
Pk k;
"""

CODE_HOLO = PK + r"""
float H = HA.x, T = HA.y, G = HA.z, SEED = HA.w;
float3 orig = k.farbe(UV);
if (H < 0.001) return orig;
float2 px = 1.0 / VS;
// ---- Glitch: Streifen springen seitlich ----
float tq = floor(T * 11.0), sl = floor(UV.y * 42.0 + frac(sin(tq) * 91.7) * 6.0);
float hs = frac(sin(sl * 12.9898 + tq * 78.233) * 43758.5453);
float2 uv = UV;
bool streif = hs < 0.18 * G;
if (streif) uv.x += (frac(sin(sl * 3.7 + tq) * 9187.3) - 0.5) * 0.07 * G;
uv.x += (frac(sin(floor(T * 23.0)) * 437.5) - 0.5) * 0.002 * G;
uv = clamp(uv, px, 1.0 - px);
float3 c = k.farbe(uv);
float sd = k.tiefe(uv), cdp = k.ctiefe(uv);
bool fig = cdp < sd - 3.0 && cdp < 1.0e5;
float z = fig ? cdp : sd;
bool himmel = z > 1.0e6;
float3 rd = normalize(-CV); float cosv = max(dot(rd, View.ViewForward), 0.05);
float pa = max(length(ddx(rd)), 1.0e-5);
float t = z / cosv;
float3 P = CP + rd * t;
// ---- Kanten aus der Tiefe (nur angedeutet) ----
float dl = k.tiefe(uv - float2(px.x, 0)), dr = k.tiefe(uv + float2(px.x, 0)), du = k.tiefe(uv - float2(0, px.y)), dd = k.tiefe(uv + float2(0, px.y));
float edge = himmel ? 0.0 : saturate((abs(dl + dr - 2 * sd) + abs(du + dd - 2 * sd)) / (sd * 0.012) - 0.35) * saturate(1.6 - sd / 60000.0);
// ---- Punkte ----
float Z = PZ.x * (streif ? 1.0 + 2.5 * G : 1.0);
float dichte = PZ.z * lerp(1.0, 0.6, smoothstep(3000.0, 15000.0, t));
float hp; float cov = himmel ? 0.0 : k.punkte(P, rd, t, pa, Z, PZ.y, dichte, hp);
float h2 = frac(hp * 91.7 + 0.31);
float fz = floor(T * NZ.z + hp * 13.0);
float fl = frac(sin(hp * 917.3 + fz * 12.9898) * 43758.5453);
float br = (NZ.x + NZ.y * hp * hp * 1.6) * lerp(1.0, 0.35 + 1.1 * fl, NZ.w);
float3 lin = pow(max(c, 0.0), 2.2);
float lum = dot(lin, float3(0.2126, 0.7152, 0.0722));
float3 pc = lerp(lum.xxx, lin, LK.z) * LK.y * br;
pc *= float3(1.0 + 0.06 * (h2 - 0.5), 1.0, 1.0 - 0.06 * (h2 - 0.5));
pc *= float3(0.74, 0.93, 1.28);
pc *= lerp(1.0, 0.6, smoothstep(200.0, 8000.0, t));
pc = pow(max(pc, 0.0), LK.w); pc = pc / (1.0 + 0.18 * pc);
float3 bg = float3(0.0025, 0.0055, 0.013) + lum * LK.x * float3(0.35, 0.65, 1.0);
float3 res = bg + pc * cov + float3(0.10, 0.30, 0.55) * edge * PZ.w;
// ---- Glitch: Realbild-Lecks (Blöcke), Risse, RGB-Versatz ----
float bt = floor(T * 9.0 + SEED);
float2 bb = floor(UV * float2(9.0, 6.0) + float2(frac(sin(bt) * 13.1), frac(sin(bt * 1.7) * 7.3)));
float hb = frac(sin(dot(bb, float2(41.3, 289.1)) + bt * 17.17) * 43758.5);
if (hb < 0.22 * G) {
  float3 lk = float3(k.farbe(uv + float2(0.004 * G, 0)).r, c.g, k.farbe(uv - float2(0.004 * G, 0)).b);
  res = lerp(res, pow(max(lk, 0.0), 2.2) * float3(0.55, 0.8, 1.15), 0.85);
}
if (streif && frac(UV.y * VS.y / 2.0 + hs * 7.0) < 0.5 * G) res += float3(0.5, 0.95, 1.4) * 0.08 * G;
res = pow(max(res, 0.0), 1.0 / 2.2);
// ---- Ziel: punktierte Umrandung, Eckklammern, Linie zum Steckbrief (Scan-Ring-Farbe) ----
float3 cy = float3(0.62, 0.92, 1.0);
if (Q.x > 0.5) {
    float s0 = k.stencil(UV), s1 = k.stencil(UV + float2(px.x * 2, 0)), s2 = k.stencil(UV + float2(0, px.y * 2));
    float rand = (abs(s0 - s1) > 0.5 || abs(s0 - s2) > 0.5) && max(s0, max(s1, s2)) > 6.5 ? 1.0 : 0.0;
    float punkt = step(0.45, frac((UV.x * VS.x + UV.y * VS.y) / 7.0 - T * 2.0));
    res = max(res, cy * rand * punkt * 1.1); if (abs(s0 - 7.0) < 0.5) res += float3(0.01, 0.03, 0.05);
    float2 p = UV * VS, a = RQ.xy * VS, b = RQ.zw * VS; float L = 18.0, w = 1.5;
    float2 da = abs(p - a), db = abs(p - b), dc = abs(p - float2(a.x, b.y)), de = abs(p - float2(b.x, a.y));
    float ecke = 0.0;
    ecke += ((da.x < w && p.y >= a.y && p.y < a.y + L) || (da.y < w && p.x >= a.x && p.x < a.x + L)) ? 1 : 0;
    ecke += ((db.x < w && p.y <= b.y && p.y > b.y - L) || (db.y < w && p.x <= b.x && p.x > b.x - L)) ? 1 : 0;
    ecke += ((dc.x < w && p.y <= b.y && p.y > b.y - L) || (dc.y < w && p.x >= a.x && p.x < a.x + L)) ? 1 : 0;
    ecke += ((de.x < w && p.y >= a.y && p.y < a.y + L) || (de.y < w && p.x <= b.x && p.x > b.x - L)) ? 1 : 0;
    float2 q0 = float2(b.x, a.y), q1 = Q.zw * VS; float2 v = q1 - q0; float tt = saturate(dot(p - q0, v) / max(dot(v, v), 1.0));
    float lin2 = length(p - (q0 + v * tt)) < 0.8 ? step(0.4, frac(tt * length(v) / 5.0)) : 0.0;
    res = max(res, cy * (saturate(ecke) * 1.2 + lin2 * 0.8));
}
// ---- Figur ausnehmen: ihr unsichtbarer Körper schreibt Custom Depth (Stencil 0) -> das Hologramm der Figur bleibt sichtbar ----
float sfig = k.stencil(UV);
float figur = (k.ctiefe(UV) < k.tiefe(UV) - 3.0 && k.ctiefe(UV) < 1.0e5 && sfig < 0.5) ? 1.0 : 0.0;
res = lerp(res, lerp(orig, res, 0.12), figur);
return lerp(orig, res, H);
"""

LB = r"""
struct Lb {
  float zei(int m, float cx, float cy) { return (float)((m >> ((int)cy * 3 + (int)cx)) & 1); }
  // Beschriftung: q = Pixel relativ zur linken oberen Ecke; Art 0..2 Code-Zeilen, 3 = Zahl
  float text(float2 q, int art, float zahl) {
    if (q.y < 0.0 || q.y >= 5.0 || q.x < 0.0 || q.x >= 88.0) return 0.0;
    int ci = (int)floor(q.x / 4.0); float cx = q.x - ci * 4.0;
    if (cx >= 3.0) return 0.0;
    int m = 0;
    const int T0[22] = {17556, 29843, 31608, 31608, 8056, 0, 17556, 9686, 31608, 4840, 23544, 27504, 25786, 0, 25786, 0, 45, 240, 21157, 45, 5265, 5265};
    const int T1[11] = {17556, 23497, 9346, 25786, 31689, 31608, 23208, 0, 1040, 9346, 31716};
    const int T2[11] = {17556, 14512, 31689, 448, 29688, 23208, 25786, 1040, 28536, 29304, 5265};
    const int DG[10] = {31599, 29850, 29671, 31207, 18925, 31183, 31695, 9511, 31727, 31215};
    if (art == 0) { if (ci >= 22) return 0.0; m = T0[ci]; }
    else if (art == 1) { if (ci >= 11) return 0.0; m = T1[ci]; }
    else if (art == 2) { if (ci >= 11) return 0.0; m = T2[ci]; }
    else { if (ci >= 10) return 0.0; if (ci == 8) m = 8192; else if (ci == 9) m = DG[0]; else m = DG[(int)fmod(floor(zahl / pow(10.0, 7.0 - ci)), 10.0)]; }
    return zei(m, cx, q.y);
  }
  float4 h44(float3 p) { float4 q = frac(float4(p.xyzx) * float4(0.1031, 0.1030, 0.0973, 0.1099)); q += dot(q, q.wzxy + 33.33); return frac((q.xxyz + q.yzzw) * q.zywx); }
  float seg(float2 p, float2 a, float2 b) { float2 v = b - a; float t = saturate(dot(p - a, v) / max(dot(v, v), 1.0)); return length(p - (a + v * t)); }
};
Lb lb;
"""

CODE_ENTH = PK + r"""
float an = E0.z, g = GL.x, T = GL.y;
float3 orig = k.farbe(UV);
if (an < 0.001 && g < 0.001) return orig;
float2 px = 1.0 / VS;
// ---- Brillen-Glitch: Streifen springen, RGB-Versatz ----
float tq = floor(T * 13.0), sl = floor(UV.y * 36.0 + frac(sin(tq) * 91.7) * 5.0);
float hs = frac(sin(sl * 12.9898 + tq * 78.233) * 43758.5453);
bool streif = hs < 0.22 * g;
float2 uv = UV;
if (streif) uv.x += (frac(sin(sl * 3.7 + tq) * 9187.3) - 0.5) * 0.06 * g;
uv = clamp(uv, px, 1.0 - px);
if (g > 0.001) orig = streif ? float3(k.farbe(uv + float2(0.004 * g, 0)).r, k.farbe(uv).g, k.farbe(uv - float2(0.004 * g, 0)).b) : k.farbe(uv);
float sd = k.tiefe(UV), cdp = k.ctiefe(UV);
bool fig = cdp < sd - 3.0 && cdp < 1.0e5;
float z = fig ? cdp : sd;
bool himmel = z > 1.0e6;
float3 rd = normalize(-CV); float cosv = max(dot(rd, View.ViewForward), 0.05);
float pa = max(length(ddx(rd)), 1.0e-5);
float t = himmel ? 1.0e7 : z / cosv;
float3 P = CP + rd * t;
float d = t * 0.01, Rf = E0.x, B = max(E0.y, 0.5);
float x = Rf - d + (k.vn(P * 0.004) - 0.5) * 1.4 * saturate(Rf / 12.0);     // > 0: Front ist durch (m)
float3 lin = pow(max(orig, 0.0), 2.2);
float lum = dot(lin, float3(0.2126, 0.7152, 0.0722));
float3 dunkel = float3(0.0015, 0.003, 0.007) * E1.z;
float3 res;
if (himmel) res = lerp(dunkel, lin, E1.y);
else {
  float mppm = pa * d;                                              // m je Pixel
  float ma = k.flaeche(P, pa, t);
  float hp; float cov = k.punkte2(P, rd, t, pa, ma, PZ.x, PZ.y, x < 0.0 ? E1.w : PZ.z, hp);
  float br = 0.45 + 0.8 * hp * hp * 1.6;
  float ring = exp(-pow(x / max(E1.x, 2.5 * mppm), 2.0));
  float3 pcol = (0.30 + 1.15 * sqrt(lum)) * float3(0.86, 0.95, 1.08) * br * E5.x * (1.0 + 2.5 * ring);
  float img = smoothstep(B * E5.z, B, x);
  res = lerp(dunkel, lin, img);
  float pk = (x < 0.0 ? 0.22 : 1.0) * (1.0 - img * 0.9);
  res = lerp(res, pcol, cov * pk);
  res += float3(0.5, 0.95, 1.4) * ring * E5.y * 0.25 * (0.4 + 0.6 * cov);
}
res = lerp(lin, res, an);
// ---- Brillen-Glitch: Blöcke kippen in die dunkle bläuliche Punktwolke (die Illusion reißt), Risse ----
if (g > 0.001) {
  float bt = floor(T * 10.0 + GL.z);
  float2 bb = floor(UV * float2(10.0, 6.0) + float2(frac(sin(bt) * 13.1), frac(sin(bt * 1.7) * 7.3)));
  float hb = frac(sin(dot(bb, float2(41.3, 289.1)) + bt * 17.17) * 43758.5);
  if (hb < GL.w * g && !himmel) {
    float hq; float cq = k.punkte2(P, rd, t, pa, k.flaeche(P, pa, t), PZ.x, PZ.y, PZ.z, hq);
    float brq = 0.45 + 0.8 * hq * hq * 1.6;
    float3 pq = lerp(lum.xxx, lin, 0.32) * 1.7 * brq * float3(0.74, 0.93, 1.28);
    pq = pow(max(pq, 0.0), 1.3); pq = pq / (1.0 + 0.18 * pq);
    res = float3(0.0025, 0.0055, 0.013) + lum * 0.035 * float3(0.35, 0.65, 1.0) + pq * cq;
  }
  if (streif && frac(UV.y * VS.y / 2.0 + hs * 7.0) < 0.5 * g) res += float3(0.5, 0.95, 1.4) * 0.07 * g;
}
return pow(max(res, 0.0), 1.0 / 2.2);
"""

# ---------------- Drohnen als feine Punktwolke (Oberflächen-Material, unlit, maskiert) ----------------
PK_FLAECHE = chr(10).join(z for z in PK.splitlines() if "SceneTextureLookup" not in z)
CODE_DROHNE = PK_FLAECHE + r"""
float3 P = WP - OP;                                             // an der Drohne kleben (sie fliegt)
float3 rd = normalize(WP - CP); float t = length(WP - CP);
float mpp = max(max(length(ddx(WP)), length(ddy(WP))), 1.0e-3);
float hp; float cov = k.punkte(P, rd, t, mpp / t, DV.y, DV.z, 1.0, hp);
float fz = floor(T * 9.0 + hp * 13.0);
float fl = frac(sin(hp * 917.3 + fz * 12.9898) * 43758.5453);
float aus = step(fl, DV.w);                                     // Ausfall: Punkte fallen flackernd weg
float br = (0.45 + 0.8 * hp * hp * 1.6) * (0.65 + 0.7 * fl);
float3 c = float3(0.55, 0.80, 1.25) * br * DV.x * EA;
return float4(c, cov * (1.0 - aus));
"""


def drohne_material(coll):
    name = "M_DrohnePunkte"; p = D + "/" + name
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("opacity_mask_clip_value", 0.35)
    try: m.set_editor_property("used_with_static_lighting", False)
    except Exception: pass
    y = [0]
    def X(c):
        y[0] += 60; return MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -900, y[0])
    pn = dict(WP=X("WorldPosition"), CP=X("CameraPositionWS"), OP=X("ObjectPositionWS"), T=X("Time"))
    ea = X("EyeAdaptationInverse"); c1 = X("Constant"); c1.set_editor_property("r", 1.0)
    en = MEL.get_material_expression_input_names(ea)
    for e_ in en: MEL.connect_material_expressions(c1, "", ea, e_)
    pn["EA"] = ea
    cp = X("CollectionParameter"); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "V6"); pn["DV"] = cp
    c = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    c.set_editor_property("code", CODE_DROHNE); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    I = []
    for n_ in pn: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_ in pn:
        if not MEL.connect_material_expressions(pn[n_], "", c, n_): log("nicht verbunden", name, n_)
    for k_, kan, mp in (("rgb", (True, True, True, False), unreal.MaterialProperty.MP_EMISSIVE_COLOR), ("a", (False, False, False, True), unreal.MaterialProperty.MP_OPACITY_MASK)):
        mk = X("ComponentMask")
        for ch, v in zip("rgba", kan): mk.set_editor_property(ch, v)
        MEL.connect_material_expressions(c, "", mk, ""); MEL.connect_material_property(mk, "", mp)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    log(name, "gebaut, Pixel-Instruktionen", MEL.get_statistics(m).get_editor_property("num_pixel_shader_instructions"))

CODE_HOLO3 = PK + LB + r"""
float4 HA = MaterialCollection0.Vectors[0], RQ = MaterialCollection0.Vectors[1], Q = MaterialCollection0.Vectors[2];
float4 PZ = MaterialCollection0.Vectors[3], LK = MaterialCollection0.Vectors[4], NZ = MaterialCollection0.Vectors[5];
float4 TR = MaterialCollection0.Vectors[6], NR = MaterialCollection0.Vectors[7];
float H = HA.x, T = HA.y, G = HA.z, SEED = HA.w;
float3 orig = k.farbe(UV);
if (H < 0.001) return orig;
float2 px = 1.0 / VS; float2 pp = UV * VS;
// ---- Glitch: Streifen springen seitlich ----
float tq = floor(T * 11.0), sl = floor(UV.y * 42.0 + frac(sin(tq) * 91.7) * 6.0);
float hs = frac(sin(sl * 12.9898 + tq * 78.233) * 43758.5453);
float2 uv = UV;
bool streif = hs < 0.18 * G;
if (streif) uv.x += (frac(sin(sl * 3.7 + tq) * 9187.3) - 0.5) * 0.07 * G;
uv.x += (frac(sin(floor(T * 23.0)) * 437.5) - 0.5) * 0.002 * G;
uv = clamp(uv, px, 1.0 - px);
float3 c = k.farbe(uv);
float sd = k.tiefe(uv), cdp = k.ctiefe(uv);
bool fig = cdp < sd - 3.0 && cdp < 1.0e5;
float z = fig ? cdp : sd;
bool himmel = z > 1.0e6;
float3 rd = normalize(-CV); float cosv = max(dot(rd, View.ViewForward), 0.05);
float pa = max(length(ddx(rd)), 1.0e-5);
float t = z / cosv;
float3 P = CP + rd * t;
float ma = k.flaeche(P, pa, t);
// ---- dunkelblaue feine Punktwolke ----
float Z = PZ.x * (streif ? 1.0 + 2.5 * G : 1.0);
float dichte = PZ.z * lerp(1.0, 0.6, smoothstep(3000.0, 15000.0, t));
float hp; float cov = himmel ? 0.0 : k.punkte2(P, rd, t, pa, ma, Z, PZ.y, dichte, hp);
float h2 = frac(hp * 91.7 + 0.31);
float fl = frac(sin(hp * 917.3 + floor(T * NZ.z + hp * 13.0) * 12.9898) * 43758.5453);
float br = (NZ.x + NZ.y * hp * hp * 1.6) * lerp(1.0, 0.35 + 1.1 * fl, NZ.w);
float3 lin = pow(max(c, 0.0), 2.2);
float lum = dot(lin, float3(0.2126, 0.7152, 0.0722));
float3 pc = lerp(lum.xxx, lin, LK.z) * LK.y * br;
pc *= float3(1.0 + 0.06 * (h2 - 0.5), 1.0, 1.0 - 0.06 * (h2 - 0.5)) * float3(0.74, 0.93, 1.28);
pc *= lerp(1.0, 0.6, smoothstep(200.0, 8000.0, t));
pc = pow(max(pc, 0.0), LK.w); pc = pc / (1.0 + 0.18 * pc);
float3 res = float3(0.0016, 0.0036, 0.009) * (1.0 + LK.x * 10.0) + pc * cov;     // Umgebung = nur Punkte auf dunklem Blau
// ---- Figur ausnehmen (ihr eigenes Hologramm bleibt) ----
float figur = (k.ctiefe(UV) < k.tiefe(UV) - 3.0 && k.ctiefe(UV) < 1.0e5 && k.stencil(UV) < 0.5) ? 1.0 : 0.0;
// Figuren (Splat-Körper, Custom Depth) als dichtere, hellere weiß-cyan Punkte statt flacher Fläche
if (figur > 0.5) {
  // je 2x2-Pixel-Zelle ein 1-px-Punkt an Zufallsstelle, neu gewürfelt mit dem Flackertakt -> dichtes Funkeln, nur innerhalb der Figur (tiefenrichtig)
  float lo = dot(pow(max(orig, 0.0), 2.2), float3(0.2126, 0.7152, 0.0722));
  float2 c2 = floor(pp / 2.0); float fq = 0.0, hq0 = 0.0;
  [unroll] for (int q = 0; q < 2; q++) {
    float4 hq = lb.h44(float3(c2 + q * 57.0, floor(T * NZ.z * 0.6 + q * 0.5) + 0.5));
    float2 pq = c2 * 2.0 + floor(hq.xy * 1.999);
    if (all(floor(pp) == pq) && hq.z < 0.85) { fq = 1.0; hq0 = hq.w; }
  }
  float bf = (0.55 + 0.9 * hq0 * hq0) * lerp(1.0, 0.45 + 1.0 * frac(hq0 * 37.3 + floor(T * NZ.z) * 0.618), NZ.w) * (0.45 + 1.1 * sqrt(lo));
  res = float3(0.004, 0.010, 0.020) + float3(0.10, 0.22, 0.30) * lo * 0.12 + float3(0.72, 0.94, 1.0) * bf * 1.5 * fq;
}
// ---- Glitch: Realbild-Lecks ----
float fn = (float)(View.FrameNumber % 9973u);
float lek = 0.0; float2 lo = float2(0, 0);
[unroll] for (int L2 = 0; L2 < 3; L2++) {
  float4 hf = lb.h44(float3(fn, L2 * 7.0 + 1.0, SEED));
  float2 S2 = floor(lerp(float2(10.0, 6.0), float2(L2 == 0 ? 70.0 : (L2 == 1 ? 180.0 : 420.0), L2 == 0 ? 40.0 : (L2 == 1 ? 110.0 : 240.0)), hf.xy * hf.xy) + 4.0);
  float2 cid = floor((pp + hf.zw * S2) / S2);
  float4 ht = lb.h44(float3(cid + L2 * 31.0, fn + 0.5));
  float rate = (TR.z * 0.05 + 0.30 * G) * (L2 == 0 ? 1.0 : (L2 == 1 ? 0.45 : 0.18));
  if (ht.x < rate) { lek = 0.65 + 0.35 * ht.w; lo = (ht.yz - 0.5) * (ht.w < 0.35 ? 60.0 : 4.0) * px; }
}
if (lek > 0.0) {
  float2 lu = clamp(uv + lo, px, 1.0 - px); float sp = 0.002 + 0.004 * G;
  float3 lk = float3(k.farbe(lu + float2(sp, 0)).r, k.farbe(lu).g, k.farbe(lu - float2(sp, 0)).b);
  res = lerp(res, pow(max(lk, 0.0), 2.2) * float3(0.62, 0.84, 1.12), lek * 0.9);
}
// ---- ausgebrannte weiße Flächen ----
float wv = k.vn(float3(UV * float2(5.0, 3.2), floor(T * 0.45) * 3.7 + SEED));
float wa = smoothstep(0.66, 0.70, wv) * smoothstep(0.18, 0.40, lum) * TR.y * (himmel ? 0.4 : 1.0);
float hw; float cw = himmel ? 0.0 : k.punkte2(P + 3.1, rd, t, pa, ma, Z, PZ.y * 1.15, 1.0, hw);
res = lerp(res, float3(0.86, 0.88, 0.90), wa * max(cw, cov));                 // ausgebrannt = dichte weiße Punkte, keine Fläche
// ---- Tracking-Kästchen auf texturierten Flächen (3 Rastergrößen), manche mit versetzter Bildkachel ----
float weiss = 0.0, schrift = 0.0;
[unroll] for (int L = 0; L < 3; L++) {
  float S = L == 0 ? 24.0 : (L == 1 ? 46.0 : 84.0);
  float2 o = float2(L * 13.7 + 5.0, L * 7.3 + 3.0);
  float2 cid = floor((pp + o) / S);
  float hc = k.h13(float3(cid, L * 31.0 + 0.5));
  float ts = floor(T * (4.0 + 5.0 * hc) + hc * 9.0);
  float4 hh = lb.h44(float3(cid + L * 17.0, ts));
  float2 cc = (cid + 0.5) * S - o;
  float2 cu = clamp(cc / VS, px, 1.0 - px);
  float l0 = dot(k.farbe(cu), float3(0.3, 0.59, 0.11));
  float gx = dot(k.farbe(cu + float2(3.0, 0) * px), float3(0.3, 0.59, 0.11)) - l0;
  float gy = dot(k.farbe(cu + float2(0, 3.0) * px), float3(0.3, 0.59, 0.11)) - l0;
  float det = k.tiefe(cu) > 1.0e6 ? 0.0 : saturate(length(float2(gx, gy)) * 7.0);
  float dens = TR.x * (L == 0 ? 0.62 : (L == 1 ? 0.38 : 0.20));
  if (hh.x < dens * (0.15 + det)) {
    float2 sz = floor(lerp(6.0, min(40.0, S * 0.85), hh.yz * hh.yz));
    float2 a = floor(cc + (hh.zw - 0.5) * (S - sz) * 0.8 - sz * 0.5) + 0.5, b = a + sz;
    if (all(pp >= a - 0.5) && all(pp <= b + 0.5)) {
      if (!(all(pp > a + 0.5) && all(pp < b - 0.5))) weiss = max(weiss, 0.62 + 0.3 * hh.y);
      else if (hh.w < 0.11 * TR.z) {
        float3 kc = k.farbe(clamp(uv + (hh.yx - 0.5) * 70.0 * px, px, 1.0 - px));
        res = pow(max(kc, 0.0), 2.2) * float3(0.9, 0.95, 1.0);
      } else if (hh.w < 0.17 * TR.z) res = lerp(res, (0.08 + 0.5 * lum).xxx, 0.85);
    }
    if (hh.y > 0.965) schrift = max(schrift, lb.text(pp - float2(b.x + 3.0, a.y), hh.z < 0.5 ? 3 : 0, 72000000.0 + hh.w * 999999.0 + ts * 13.0) * 0.8);
  }
}
// ---- Hitboxen aus Python (Glieder, Figuren, Drohnen, Objekte), Verbindungslinien, Beschriftungen ----
int nr = (int)NR.x;
float hit = 0.0, lin2 = 0.0;
[loop] for (int i = 0; i < 40; i++) {
  if (i >= nr) break;
  float4 r = MaterialCollection0.Vectors[8 + i] * VS.xyxy;
  if (r.z <= r.x) continue;
  bool aussen = all(pp >= r.xy - 0.5) && all(pp <= r.zw + 0.5);
  bool innen = all(pp > r.xy + 0.5) && all(pp < r.zw - 0.5);
  if (aussen && !innen) hit = 1.0;
  float2 ec = min(abs(pp - r.xy), abs(pp - r.zw));                      // kräftigere Ecken
  if (aussen && ec.x < 4.0 && ec.y < 4.0 && (abs(pp.x - r.x) < 1.6 || abs(pp.x - r.z) < 1.6 || abs(pp.y - r.y) < 1.6 || abs(pp.y - r.w) < 1.6)) hit = 1.0;
  float hi = frac(sin(i * 12.9898 + 4.1) * 43758.5453);
  if (hi < 0.55) schrift = max(schrift, lb.text(pp - float2(r.z + 3.0, r.y + 1.0 + (hi < 0.2 ? 7.0 : 0.0)), i % 4 == 0 ? 3 : (i % 4 == 1 ? 0 : (i % 4 == 2 ? 3 : (hi < 0.3 ? 1 : 2))), 72215970.0 + hi * 99999.0 + floor(T * (3.0 + 9.0 * hi)) * 17.0));
  if (i < 14 && TR.w > 0.0) {
    int j = (i * 7 + 3) % max(nr, 1);
    float4 r2 = MaterialCollection0.Vectors[8 + j] * VS.xyxy;
    if (r2.z > r2.x && j != i) lin2 = max(lin2, saturate(1.0 - k.h13(float3(i, j, floor(T * 2.0))) * 0.0) * saturate(0.9 - lb.seg(pp, r.xy, float2(r2.z, r2.y))));
  }
}
float3 w = float3(0.93, 0.96, 1.0);
res = lerp(res, w, saturate(weiss * 0.85 + hit + lin2 * 0.55 * TR.w + schrift));
// lange Linien quer übers Bild am oberen Rand (wie die Referenz), wechseln alle paar Bilder
float lt = floor(T * 3.0 + SEED);
[unroll] for (int m = 0; m < 3; m++) {
  float4 hl = lb.h44(float3(m, lt, 7.0));
  float2 a = float2(hl.x * VS.x, (0.01 + 0.12 * hl.y) * VS.y), b = float2(hl.z * VS.x, (0.01 + 0.10 * hl.w) * VS.y);
  res = lerp(res, w, saturate(0.8 - lb.seg(pp, a, b)) * 0.5 * TR.w);
}
if (streif && frac(UV.y * VS.y / 2.0 + hs * 7.0) < 0.5 * G) res += float3(0.5, 0.95, 1.4) * 0.08 * G;
res = pow(max(res, 0.0), 1.0 / 2.2);
// ---- Ziel: punktierte Umrandung, Eckklammern, Linie zum Steckbrief ----
if (Q.x > 0.5) {
    float s0 = k.stencil(UV), s1 = k.stencil(UV + float2(px.x * 2, 0)), s2 = k.stencil(UV + float2(0, px.y * 2));
    float rand = (abs(s0 - s1) > 0.5 || abs(s0 - s2) > 0.5) && max(s0, max(s1, s2)) > 6.5 ? 1.0 : 0.0;
    float punkt = step(0.45, frac((UV.x * VS.x + UV.y * VS.y) / 7.0 - T * 2.0));
    res = max(res, rand * punkt * 1.1);
    float2 a = RQ.xy * VS, b = RQ.zw * VS; float L = 18.0, ww = 1.5;
    float2 da = abs(pp - a), db = abs(pp - b), dc = abs(pp - float2(a.x, b.y)), de = abs(pp - float2(b.x, a.y));
    float ecke = 0.0;
    ecke += ((da.x < ww && pp.y >= a.y && pp.y < a.y + L) || (da.y < ww && pp.x >= a.x && pp.x < a.x + L)) ? 1 : 0;
    ecke += ((db.x < ww && pp.y <= b.y && pp.y > b.y - L) || (db.y < ww && pp.x <= b.x && pp.x > b.x - L)) ? 1 : 0;
    ecke += ((dc.x < ww && pp.y <= b.y && pp.y > b.y - L) || (dc.y < ww && pp.x >= a.x && pp.x < a.x + L)) ? 1 : 0;
    ecke += ((de.x < ww && pp.y >= a.y && pp.y < a.y + L) || (de.y < ww && pp.x <= b.x && pp.x > b.x - L)) ? 1 : 0;
    float2 q0 = float2(b.x, a.y), q1 = Q.zw * VS; float2 v = q1 - q0; float tt = saturate(dot(pp - q0, v) / max(dot(v, v), 1.0));
    float l3 = length(pp - (q0 + v * tt)) < 0.8 ? step(0.4, frac(tt * length(v) / 5.0)) : 0.0;
    res = max(res, saturate(ecke) * 1.2 + l3 * 0.8);
}
return lerp(orig, res, H);
"""


def holo3_material(coll):
    name = "M_PP_Holo3"; p = D + "/" + name
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    y = [0]
    def X(c):
        y[0] += 60; return MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -900, y[0])
    pn = {"UV": X("ScreenPosition"), "VS": X("ViewSize"), "CP": X("CameraPositionWS"), "CV": X("CameraVectorWS")}
    st = unreal.SceneTextureId
    for kname, sid in (("S0", st.PPI_POST_PROCESS_INPUT0), ("S1", st.PPI_SCENE_DEPTH), ("S2", st.PPI_CUSTOM_DEPTH), ("S3", st.PPI_CUSTOM_STENCIL)):
        e = X("SceneTexture"); e.set_editor_property("scene_texture_id", sid); pn[kname] = e
    cp = X("CollectionParameter"); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "V0"); pn["MPC"] = cp
    c = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    c.set_editor_property("code", CODE_HOLO3); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    I = []
    for n_ in pn: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_ in pn:
        aus = "ViewportUV" if n_ == "UV" else ("Color" if n_ in ("S0", "S1", "S2", "S3") else "")
        if not MEL.connect_material_expressions(pn[n_], aus, c, n_) and not MEL.connect_material_expressions(pn[n_], "", c, n_): log("nicht verbunden", name, n_)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    log(name, "gebaut, Pixel-Instruktionen", MEL.get_statistics(m).get_editor_property("num_pixel_shader_instructions"))


def mpc_bau(p, werte):
    c = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(p.rsplit("/", 1)[1], p.rsplit("/", 1)[0], unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    v = []
    for i, dv in enumerate(werte):
        e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "V%d" % i); e.set_editor_property("default_value", unreal.LinearColor(*dv)); v.append(e)
    c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c); log("MPC", p, len(v)); return c


def pid(coll, name):
    for e in coll.get_editor_property("vector_parameters"):
        if str(e.get_editor_property("parameter_name")) == name: return e.get_editor_property("id")
    raise KeyError(name)


def pp_material(name, code, eingaenge):
    """eingaenge: {Pinname: (MPC, 'Vn')} zusätzlich zu UV, VS, CP, CV und den Szenentexturen"""
    p = D + "/" + name
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    y = [0]
    def X(c):
        y[0] += 60; return MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -900, y[0])
    Lk = MEL.connect_material_expressions; pn = {}
    pn["UV"] = X("ScreenPosition"); pn["VS"] = X("ViewSize"); pn["CP"] = X("CameraPositionWS"); pn["CV"] = X("CameraVectorWS")
    st = unreal.SceneTextureId
    for kname, sid in (("S0", st.PPI_POST_PROCESS_INPUT0), ("S1", st.PPI_SCENE_DEPTH), ("S2", st.PPI_CUSTOM_DEPTH), ("S3", st.PPI_CUSTOM_STENCIL)):
        e = X("SceneTexture"); e.set_editor_property("scene_texture_id", sid); pn[kname] = e     # bindet die Texturen (Zugriff im Code per Nummer)
    for pin, (coll, vn) in eingaenge.items():
        cp = X("CollectionParameter"); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", vn)
        try: cp.set_editor_property("parameter_id", pid(coll, vn))
        except Exception as e: log("MPC-Id", pin, e)
        pn[pin] = cp
    c = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    c.set_editor_property("code", code); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    namen = list(pn); I = []
    for n_ in namen: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_ in namen:
        aus = "ViewportUV" if n_ == "UV" else ("Color" if n_ in ("S0", "S1", "S2", "S3") else "")
        if not Lk(pn[n_], aus, c, n_) and not Lk(pn[n_], "", c, n_): log("nicht verbunden", name, n_)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    s = MEL.get_statistics(m); log(name, "gebaut, Pixel-Instruktionen", s.get_editor_property("num_pixel_shader_instructions"))


try:
    ce = mpc_bau(D + "/MPC_Effekte", VORGABE)
    ch = eal.load_asset("/Game/Spiel/Holo/MPC_Holo")
    if not ch: raise RuntimeError("MPC_Holo fehlt")
    pp_material("M_PP_Holo2", CODE_HOLO, {"HA": (ch, "V0"), "RQ": (ch, "V1"), "Q": (ch, "V2"), "PZ": (ce, "V2"), "LK": (ce, "V3"), "NZ": (ce, "V4")})
    pp_material("M_PP_Enthuellen", CODE_ENTH, {"E0": (ce, "V0"), "E1": (ce, "V1"), "PZ": (ce, "V2"), "E5": (ce, "V5"), "GL": (ce, "V7")})
    drohne_material(ce)
    h3 = [(0, 0, 0, 0), (0.4, 0.4, 0.6, 0.6), (0, 0, 0.7, 0.4), (2.6, 0.62, 1.0, 0.10), (0.035, 1.7, 0.32, 1.3), (0.45, 0.8, 7.0, 0.35),
          (1.0, 0.6, 1.0, 1.0), (0, 0, 0, 0)] + [(1, 1, 0, 0)] * 40
    holo3_material(mpc_bau(D + "/MPC_Holo3", h3))
except Exception: log("FEHLER", traceback.format_exc())
log("ENDE"); unreal.SystemLibrary.quit_editor()

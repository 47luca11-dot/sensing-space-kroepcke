# schnee_bau.py (08.12.): Schneesturm-Modus (Taste Ä) des Kröpcke-Spiels – MPC_Schnee, M_PP_Schnee, M_PP_SchneeDecke, S_Schneesturm.
# Vorbild: Whiteout-Video (three.js-Post 03.12.): kaum Sicht, waagerecht treibende Schlieren, Schneefegen am Boden, Böen-Schleier, flaches Licht,
# Schnee auf allen Oberseiten und an der Windseite von Pfosten/Fassaden.
#  - M_PP_SchneeDecke (vor der Transluzenz): Schneedecke aus GBuffer (Normale, Grundfarbe); Licht aus Szene/Grundfarbe geschätzt, Schatten bläulich.
#  - M_PP_Schnee (vor Bloom, HDR): Böen als Dichtefeld (3 Oktaven, windgestreckt, am Boden dichter), 14 Schritte Ray-March; Flocken als echte
#    3D-Gitterzellen (DDA, 3 Ebenen 0,5/1/2 m), je Flocke Bewegungsunschärfe (Strich entlang Wind), Unschärfe nah an der Kamera, verdeckt von Szene
#    und Figur (Custom Depth des unsichtbaren Körpers).
# MPC_Schnee: V0 (Anteil, Zeit, Böe, Sicht m), V1 (Wind m/s xyz, Turbulenz), V2 (Licht rgb, Flockendichte), V3 (Decke, PreExposure an, Belichtungszeit s, Böenstärke),
#             V4 (Flocken-Versatz m mod 512, Fusshöhe m), V5 (Böen-Versatz im Windrahmen mod 512, Windwinkel rad)
# Bauen: PowerShell gs2_lauf_schnee.ps1 schnee_bau.py, dann Content/Spiel/Schneesturm/*.uasset nach KroepckeUE kopieren (Testspiel vorher schließen).
import unreal, time, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\gs2_log.txt"; T0 = time.time()
WAV = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\schnee\S_Schneesturm.wav"
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); D = "/Game/Spiel/Schneesturm"
open(LOG, "w").close()


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


HILF = r"""
struct Hlp {
  float h13(float3 p) { p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float3 h33(float3 p) { p = frac(p * float3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return frac((p.xxy + p.yxx) * p.zyx); }
  float3 wr(float3 c, float3 per) { return c - per * floor(c / per); }
  // Wertrauschen, in x/y periodisch (per in Zellen), z frei
  float vn(float3 p, float3 per) {
    float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    float a = h13(wr(i, per)), b = h13(wr(i + float3(1, 0, 0), per)), c = h13(wr(i + float3(0, 1, 0), per)), d = h13(wr(i + float3(1, 1, 0), per));
    float e = h13(wr(i + float3(0, 0, 1), per)), g = h13(wr(i + float3(1, 0, 1), per)), k = h13(wr(i + float3(0, 1, 1), per)), l = h13(wr(i + float3(1, 1, 1), per));
    return lerp(lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y), lerp(lerp(e, g, f.x), lerp(k, l, f.x), f.y), f.z);
  }
};
Hlp h;
"""

# ---------------- Flocken + Böen + Whiteout (vor Bloom, nach Transluzenz) ----------------
CODE_STURM = HILF + r"""
float4 A = MaterialCollection0.Vectors[0], W = MaterialCollection0.Vectors[1], LS = MaterialCollection0.Vectors[2], DD = MaterialCollection0.Vectors[3];
float4 O1 = MaterialCollection0.Vectors[4], O2 = MaterialCollection0.Vectors[5];
float3 col = SC.rgb;
float H = A.x;
if (H < 0.001) return col;
float T = A.y, G = A.z;
float PE = lerp(1.0, View.PreExposure, DD.y);
float3 L = LS.rgb * PE;
float3 ro = CP * 0.01;
float3 rd = normalize(-CV);
float cosv = max(dot(rd, View.ViewForward), 0.05);
float tS = SD.r > 1.0e7 ? 1.0e5 : SD.r * 0.01 / cosv;
// Figur: unsichtbarer Körper schreibt Custom Depth (Stencil 0) -> dort endet der Strahl an der Figur
float cdep = CD.r;
bool fig = cdep < SD.r - 3.0 && cdep < 1.0e5 && ST.r < 0.5;
if (fig) tS = min(tS, cdep * 0.01 / cosv);
float tEnd = tS;
// ---- Schnee auf der Figur: Körperposition aus der Custom Depth (unsichtbarer Körper unter dem Splat), Normale aus Nachbarpixeln (±2 px, je Achse die
//      Seite mit dem kleineren Tiefensprung -> keine Silhouetten-Ränder), Rauschen im Figur-Rahmen (V42 = Figur m, Blickwinkel rad)
float fs = O2.z * H;
if (fig && fs > 0.001) {
  float2 buv = GetDefaultSceneTextureUV(Parameters, 13);
  float2 ib = View.BufferSizeAndInvSize.zw * 2.0;
  float3 drx = ddx(rd) * 2.0, dry = ddy(rd) * 2.0;                       // Strahlrichtung ändert sich linear -> glatt
  float3 fp = ro + rd * (cdep * 0.01 / cosv);
  float3 P[4];
  float2 oo[4] = { float2(1, 0), float2(-1, 0), float2(0, 1), float2(0, -1) };
  float3 rr[4] = { drx, -drx, dry, -dry };
  [unroll] for (int q = 0; q < 4; q++) {
    float dq = SceneTextureLookup(buv + oo[q] * ib, 13, false).r;
    float3 rq = normalize(rd + rr[q]);
    P[q] = ro + rq * (min(dq, cdep + 40.0) * 0.01 / max(dot(rq, View.ViewForward), 0.05));
  }
  float3 ex = (abs(dot(P[0] - fp, rd)) < abs(dot(P[1] - fp, rd))) ? P[0] - fp : fp - P[1];
  float3 ey = (abs(dot(P[2] - fp, rd)) < abs(dot(P[3] - fp, rd))) ? P[2] - fp : fp - P[3];
  float3 FN = normalize(cross(ey, ex) + 1.0e-7);
  if (dot(FN, -rd) < 0.0) FN = -FN;
  float glatt = saturate(1.0 - min(abs(dot(ex, rd)), abs(dot(ey, rd))) / 0.05); // ganz steile Kanten (Silhouette) -> kein Schnee
  float4 FG = MaterialCollection0.Vectors[42];
  float3 lq = fp - FG.xyz; float cy = cos(-FG.w), sy = sin(-FG.w);
  lq = float3(cy * lq.x - sy * lq.y, sy * lq.x + cy * lq.y, lq.z);
  float3 big = float3(1.0e6, 1.0e6, 1.0e6);
  float f1 = h.vn(lq * 26.0, big), f2 = h.vn(lq * 85.0 + 3.1, big), f3 = h.vn(lq * 7.0 + 7.7, big), f4 = h.vn(lq * 210.0 + 1.3, big);
  float2 wdf = normalize(W.xy + 1.0e-4);
  float luvf = saturate(dot(FN.xy, -wdf)) * saturate(1.1 - abs(FN.z));
  float potf = max(smoothstep(0.35, 0.9, FN.z), 0.55 * smoothstep(0.35, 0.85, luvf));
  float korn = 0.40 * f1 + 0.25 * f2 + 0.20 * f3 + 0.15 * f4;              // körnig, krustig statt großer Flecken
  float mf = saturate((potf * (0.25 + 0.95 * korn) - (1.0 - fs) * 0.95 - 0.12) / 0.16) * glatt;
  float3 cf = L * 0.78 * (0.68 + 0.32 * saturate(FN.z)) * (0.92 + 0.14 * f4);
  col = lerp(col, cf, mf * 0.9);
}
// ---- Pixel-Zittern (für TSR), wechselt jedes Bild ----
float2 px = UV * VS;
float jit = h.h13(float3(px, frac(T * 7.123) * 1031.0));          // weißes Rauschen je Bild (kein Streifenmuster), TSR glättet
// ---- Böen-Dichtefeld im Windrahmen ----
float th = O2.w; float cs = cos(th), sn = sin(th);
float sig0 = 3.0 / max(A.w, 5.0);                      // Grund-Whiteout: Sichtweite A.w
float sigG = 0.20 * H * DD.w;                          // Böen-Schleier zusätzlich, Stärke aus V3.w
float tMax = min(tEnd, 75.0);
float Tr = 1.0; float acc = 0.0;
const int NV = 18;
float sp = 0.0;
[loop] for (int i = 0; i < NV; i++) {
  float u0 = (i + jit) / NV, u1 = (i + 1.0 + jit) / NV;
  float ta = tMax * u0 * u0, tb = min(tMax * u1 * u1, tMax);
  float dt = max(tb - ta, 0.0);
  if (dt <= 0.0) break;
  float t = 0.5 * (ta + tb);
  float3 p = ro + rd * t;
  float hgt = p.z - O1.w;
  float2 pr = float2(cs * p.x + sn * p.y, -sn * p.x + cs * p.y);
  float3 q = float3(pr, p.z) - O2.xyz;
  // Wirbel: langsames Wogen quer zum Wind
  q.y += 0.9 * sin(q.x * 0.11 + T * 0.6) ; q.z += 0.5 * sin(q.x * 0.17 - T * 0.8);
  float n = 0.55 * h.vn(q * float3(1.0 / 16.0, 1.0 / 8.0, 1.0 / 5.0), float3(32, 64, 1.0e6))
          + 0.30 * h.vn(q * float3(1.0 / 8.0, 1.0 / 4.0, 1.0 / 2.5) + 17.3, float3(64, 128, 1.0e6))
          + 0.15 * h.vn(q * float3(1.0 / 4.0, 1.0 / 2.0, 1.0 / 1.2) + 41.7, float3(128, 256, 1.0e6));
  float dsch = saturate((n - (0.66 - 0.30 * G)) * 3.2);
  float boden = exp(-max(hgt, 0.0) / 2.2);
  // Schneefegen: schnelle, flache Schlieren bis ~1 m über dem Boden
  float fe = 0.0;
  if (hgt < 2.0) {
    float nf = h.vn(q * float3(1.0 / 2.0, 1.0 / 0.5, 1.0 / 0.25) + float3(T * 1.5, 0, 0), float3(256, 1024, 1.0e6));
    fe = saturate((nf - 0.45) * 2.5) * exp(-max(hgt, 0.0) / 0.45) * (0.5 + 0.8 * G);
  }
  float sig = sig0 * (0.55 + 0.9 * n) + sigG * dsch * (0.35 + 0.65 * boden) + 0.45 * H * DD.w * fe;
  float a = 1.0 - exp(-sig * dt);
  acc += Tr * a; Tr *= 1.0 - a;
}
// Rest bis zur Szene: gleichmäßiger Whiteout
float rest = max(tEnd - tMax, 0.0);
float ar = 1.0 - exp(-sig0 * rest);
acc += Tr * ar; Tr *= 1.0 - ar;
// leicht bläulich in der Tiefe, heller zur Sonne hin (diffuser Lichthof)
float3 sunD = normalize(float3(0.35, -0.25, 0.9));
float3 Lv = L * (0.96 + 0.10 * pow(saturate(dot(rd, sunD)), 3.0));
float3 o = col * Tr + Lv * acc * H + col * (1.0 - H) * (1.0 - Tr);
// ---- Flocken: 3 Gitterebenen, Striche entlang des Windes ----
float3 vel = W.xyz;
float shut = DD.z;
float pixA = 2.0 / (View.ViewToClip[1][1] * VS.y);      // Winkel je Pixel aus der Projektion
float fokus = 3.1;
float aFl = 0.0;
[loop] for (int lv = 0; lv < 3; lv++) {
  float cell = lv == 0 ? 0.32 : (lv == 1 ? 0.8 : 1.6);
  float t0 = lv == 0 ? 0.25 : (lv == 1 ? 4.0 : 10.0);
  float t1 = lv == 0 ? 4.0 : (lv == 1 ? 10.0 : 26.0);
  t1 = min(t1, tEnd);
  if (t0 >= t1) continue;
  float per = floor(512.0 / cell + 0.5);
  float dens = LS.w * H * (lv == 0 ? 0.8 : (lv == 1 ? 0.9 : 0.95)) * (0.8 + 0.4 * G);
  float3 off = O1.xyz;
  float3 pos = (ro - off) / cell + rd * (t0 / cell);
  float3 c = floor(pos);
  float3 stp = float3(rd.x >= 0 ? 1.0 : -1.0, rd.y >= 0 ? 1.0 : -1.0, rd.z >= 0 ? 1.0 : -1.0);
  float3 ird = 1.0 / max(abs(rd), 1.0e-5);
  float3 tD = ird;
  float3 tN = (c + max(stp, 0.0) - pos) * stp * ird;
  float sEnd = (t1 - t0) / cell;
  float s = 0.0;
  [loop] for (int k = 0; k < 34; k++) {
    float3 cw = h.wr(c, float3(per, per, per));
    float hs = h.h13(cw + lv * 19.19);
    if (hs < dens) {
      float3 r3 = h.h33(cw + lv * 7.7 + 3.1);
      float3 fc = c + 0.22 + 0.56 * r3;
      fc += 0.10 * sin(T * (1.7 + 2.3 * r3.yzx) + r3 * 6.2832);
      float3 a = fc * cell + off;
      float3 vf = vel * (0.8 + 0.4 * r3.y) + float3(0.0, 0.0, (r3.z - 0.5) * 2.4);   // je Flocke eigenes Tempo, mal steigend, mal fallend
      float3 ba = -vf * shut;
      float3 w0 = ro - a;
      float bb = dot(rd, ba), cc = dot(ba, ba), dd = dot(rd, w0), ee = dot(ba, w0);
      float den = max(cc - bb * bb, 1.0e-7);
      float u = saturate((ee - bb * dd) / den);
      float3 qp = a + ba * u;
      float tr = dot(qp - ro, rd);
      if (tr > 0.08 && tr < tEnd) {
        float dist = length(ro + rd * tr - qp);
        float r0 = 0.0035 + 0.0075 * r3.x * r3.x;
        float coc = 0.0038 * abs(tr - fokus) / fokus;
        float re = sqrt(r0 * r0 + (pixA * tr) * (pixA * tr) + coc * coc);
        float lp = length(ba - rd * bb);
        float al = exp(-dist * dist / (re * re)) * (r0 * r0) / (re * re) * (2.0 * re / (2.0 * re + lp));
        al *= exp(-sig0 * tr) * (0.75 + 0.5 * r3.z);
        al *= (0.3 + 0.7 * sin(3.14159 * u)) * lerp(0.2, 1.0, smoothstep(0.35, 1.4, tr));   // Strich läuft aus; ganz nah wenige
        aFl += al;
      }
    }
    if (tN.x < tN.y && tN.x < tN.z) { s = tN.x; tN.x += tD.x; c.x += stp.x; }
    else if (tN.y < tN.z) { s = tN.y; tN.y += tD.y; c.y += stp.y; }
    else { s = tN.z; tN.z += tD.z; c.z += stp.z; }
    if (s > sEnd) break;
  }
}
aFl = 1.0 - exp(-aFl * 2.6);
o = lerp(o, L * 1.08, aFl);
return o;
"""

# ---------------- Schneedecke (vor Transluzenz) ----------------
CODE_DECKE = HILF + r"""
float4 A = MaterialCollection0.Vectors[0], W = MaterialCollection0.Vectors[1], LS = MaterialCollection0.Vectors[2], DD = MaterialCollection0.Vectors[3];
float4 O2 = MaterialCollection0.Vectors[5];
float4 HC = MaterialCollection0.Vectors[6], HF = MaterialCollection0.Vectors[7], HR = MaterialCollection0.Vectors[8], HU = MaterialCollection0.Vectors[9];
float3 col = SC.rgb;
float cov = DD.x * A.x;
if (cov < 0.001 || SD.r > 1.0e7) return col;
float3 N = normalize(WN.rgb + 1.0e-5);
float3 bc = BC.rgb;
float T_ = A.y;
float3 p = WP * 0.01;
float th = O2.w; float cs = cos(th), sn = sin(th);
float2 pr = float2(cs * p.x + sn * p.y, -sn * p.x + cs * p.y);
float3 big = float3(1.0e6, 1.0e6, 1.0e6);
float n1 = h.vn(float3(pr.x * 0.30, pr.y * 1.40, p.z * 0.5), big);      // Verwehungen, längs zum Wind
float n2 = h.vn(p * 2.6 + 5.1, big);                                    // Körnung
float n3 = h.vn(float3(pr.x * 0.07, pr.y * 0.22, p.z * 0.1) + 9.4, big); // große Flecken
float n4 = h.vn(p * 9.0 + 2.2, big);
float up = N.z;
float top = smoothstep(0.42, 0.85, up + (n2 - 0.5) * 0.3);
// ---- Wetterschutz: Höhenkarte aus einer schrägen Orthokamera (blickt in Fallrichtung des Schnees). Was die Kamera nicht sieht, liegt im Schutz
//      (unter Dächern, Schirmen, Arkaden, Leeseiten). HC = Kamera (m) + Breite, HF/HR/HU = Achsen, HF.w = Karte gültig
float frei = 1.0;
if (HF.w > 0.5) {
  float3 rel = p - HC.xyz;
  float2 huv = float2(0.5 + dot(rel, HR.xyz) / HC.w, 0.5 - dot(rel, HU.xyz) / HC.w);
  float own = dot(rel, HF.xyz);
  float rnd = saturate(min(min(huv.x, 1.0 - huv.x), min(huv.y, 1.0 - huv.y)) * 14.0);
  if (rnd > 0.0) {
    float tx = 1.0 / 1024.0;
    float ndf = max(dot(N, -HF.xyz), 0.12);
    float bias = 0.10 + min(0.28 * sqrt(max(1.0 - ndf * ndf, 0.0)) / ndf, 1.6);   // schräge/steile Flächen: Nachbartexel liegen tiefer/höher
    float s = 0.0;
    float rot = h.h13(floor(p * 7.0)) * 6.2832;
    [unroll] for (int k = 0; k < 8; k++) {
      float an = k * 0.7854 + rot;
      float2 o = float2(cos(an), sin(an)) * ((k & 1) ? 3.2 : 1.4) * tx;
      float cap = Texture2DSampleLevel(HM, HMSampler, huv + o, 0).r * 0.01;
      s += saturate(1.0 - (own - cap - bias) / 0.35);
    }
    float cap0 = Texture2DSampleLevel(HM, HMSampler, huv, 0).r * 0.01;
    s += 4.0 * saturate(1.0 - (own - cap0 - bias) / 0.35);
    frei = lerp(1.0, s / 12.0, rnd);
  }
}
// ---- Fußspuren: bis 32 Abdrücke (V10..V41: x, y m, Richtung rad, Geburt s), HR.w = Anzahl, HU.w = Zeit bis zugeweht (s)
float spur = 0.0, rand_ = 0.0;
int NP = (int)HR.w;
if (up > 0.6 && NP > 0) {
  [loop] for (int k = 0; k < NP; k++) {
    float4 F4 = MaterialCollection0.Vectors[10 + k];
    float2 d = p.xy - F4.xy;
    if (dot(d, d) > 0.09) continue;
    float c_ = cos(F4.z), s_ = sin(F4.z);
    float al = d.x * c_ + d.y * s_, ac = -d.x * s_ + d.y * c_;
    float wdt = 0.046 + 0.016 * saturate(al / 0.14 + 0.5);              // Ballen breiter als Ferse
    float e = length(float2(al / 0.145, ac / wdt));
    float alt = saturate((T_ - F4.w) / max(HU.w, 1.0));
    float m = (1.0 - smoothstep(0.78, 1.0, e)) * (1.0 - alt * alt);
    float r = smoothstep(0.85, 1.0, e) * (1.0 - smoothstep(1.0, 1.35, e)) * (1.0 - alt);
    spur = max(spur, m); rand_ = max(rand_, r);
  }
}
float2 wd = normalize(W.xy + 1.0e-4);
float luv = saturate(dot(N.xy, -wd)) * saturate(1.0 - abs(up) * 1.3);  // Windseite (angeklebter Schnee)
float n5 = h.vn(p * 23.0 + 7.7, big);
float n6 = h.vn(float3(pr.y * 7.0, pr.x * 7.0, p.z * 1.3) + 3.3, big);    // senkrechte Schlieren
// Windseite: dünner, feinkörniger Anflug (keine großen Flecken auf Fassaden), am Fuß der Wände (Spritzschnee bis ~0,6 m) und an Kanten dichter
float hgtD = p.z - MaterialCollection0.Vectors[4].w;
float fussnah = exp(-max(hgtD, 0.0) / 0.6);
float seite = saturate(luv * 1.4 - 0.35) * (0.42 + 0.40 * fussnah) * saturate(0.55 + 0.55 * (n5 - 0.5) * 2.0 * 0.5 + 0.35 * (n4 - 0.5) + 0.25 * (n6 - 0.5));
float unten = saturate(-up);                                               // Unterseiten bleiben frei
float fr = smoothstep(0.05, 0.75, frei);
float pot = top * (1.0 - unten) * fr;
float g = saturate((pot * (0.70 + 0.55 * n3) - (1.0 - cov) * 1.15) / 0.28);
float gS = seite * (1.0 - unten) * fr * saturate(cov * 1.3);                  // Wand: weicher Film (Teildeckung), keine harten Flecken
g *= 1.0 - 0.45 * spur * (1.0 - cov * 0.6);                              // Abdruck: Schnee festgetreten, früh scheint Pflaster durch
float kahl = smoothstep(0.66, 0.84, n1) * top * 0.5;                     // vom Wind freigefegte Streifen
g *= 1.0 - kahl;
g = max(g, gS);
if (g <= 0.001) return col;
float3 lw3 = float3(0.2126, 0.7152, 0.0722);
float PE = lerp(1.0, View.PreExposure, DD.y);
float Lw = max(dot(LS.rgb, lw3) * PE, 1.0e-6);
float lb = max(dot(bc, lw3), 0.035);
float Ecol = clamp(dot(col, lw3) / lb, 0.18 * Lw, 1.15 * Lw);
// dicke Decke ist glatt: Licht aus dem bedeckten Himmel (Neigung, Schutz) statt aus dem Untergrund -> keine Fugen/Pflasterränder im Schnee
float Emod = Lw * (0.60 + 0.40 * saturate(up)) * (0.62 + 0.38 * frei);
float E = lerp(Ecol, min(Emod, max(Ecol, 0.55 * Lw) * 1.6), max(top * smoothstep(0.2, 0.9, cov) * 0.85, (1.0 - top) * 0.7));
float sh = saturate(E / Lw);
float3 tint = LS.rgb / max(dot(LS.rgb, lw3), 1.0e-6);
float3 kalt = lerp(float3(0.78, 0.89, 1.14), float3(1.0, 1.0, 1.0), smoothstep(0.25, 0.9, sh));
float korn = 0.95 + 0.06 * n2 + 0.03 * n4 + 0.04 * (n1 - 0.5);
float3 schnee = tint * kalt * E * 0.86 * korn;
// Abdruck: Boden der Mulde im Schatten der Wände (bläulich, dunkler), Rand aufgeworfen etwas heller
schnee *= lerp(float3(1, 1, 1), float3(0.50, 0.58, 0.74), spur * 0.95);
schnee *= 1.0 + 0.08 * rand_;
// Seitenschnee dünner: Untergrund scheint durch
float dicht = lerp(0.82, 1.0, top);
return lerp(col, schnee, g * dicht);
"""


def mpc(p):
    if eal.does_asset_exist(p): c = eal.load_asset(p)
    else:
        d, n = p.rsplit("/", 1); c = AT.create_asset(n, d, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    v = []
    std = [(0, 0, 0, 60), (12, 4, -1.2, 1), (4000, 4080, 4250, 0.8), (0, 1, 0.008, 0), (0, 0, 0, 0), (0, 0, 0, 0.3),
           (0, 0, 0, 102.4), (0, 0, -1, 0), (0, 1, 0, 0), (1, 0, 0, 40)] + [(0, 0, 0, -1000)] * 32 + [(0, 0, 0, 0)]      # V6..V9 Höhenkarte, V10..V41 Fußspuren, V42 Figur
    for i, dv in enumerate(std):
        e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "V%d" % i); e.set_editor_property("default_value", unreal.LinearColor(*dv)); v.append(e)
    c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c); return c


def material(name, code, ort, coll, hm=None):
    p = D + "/" + name
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", ort)
    try: m.set_editor_property("blendable_output_alpha", False)
    except Exception: pass
    X = lambda c, y: MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -900, y); Lk = MEL.connect_material_expressions; pn = {}
    pn["UV"] = X("ScreenPosition", 0); pn["VS"] = X("ViewSize", 60); pn["WP"] = X("WorldPosition", 100)
    pn["CP"] = X("CameraPositionWS", 140); pn["CV"] = X("CameraVectorWS", 180)
    st = unreal.SceneTextureId
    for i, (k, sid) in enumerate((("SC", st.PPI_POST_PROCESS_INPUT0), ("SD", st.PPI_SCENE_DEPTH), ("WN", st.PPI_WORLD_NORMAL), ("ST", st.PPI_CUSTOM_STENCIL),
                                  ("CD", st.PPI_CUSTOM_DEPTH), ("BC", st.PPI_BASE_COLOR))):
        e = X("SceneTexture", 240 + 60 * i); e.set_editor_property("scene_texture_id", sid); pn[k] = e
    cp = X("CollectionParameter", 700); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "V0")
    try: cp.set_editor_property("parameter_id", coll.get_editor_property("vector_parameters")[0].get_editor_property("id"))
    except Exception as e: log("MPC-Id", e)
    pn["MPC"] = cp
    if hm:
        to = X("TextureObject", 800); to.set_editor_property("texture", hm)
        try: to.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        except Exception as e: log("sampler", e)
        pn["HM"] = to
    c = X("Custom", -300); c.set_editor_property("code", code); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    namen = list(pn); I = []
    for n_ in namen: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_ in namen:
        aus = "ViewportUV" if n_ == "UV" else ("Color" if n_ in ("SC", "SD", "WN", "ST", "CD", "BC") else "")
        if not Lk(pn[n_], aus, c, n_) and not Lk(pn[n_], "", c, n_): log("nicht verbunden", name, n_)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    s = MEL.get_statistics(m); log(name, "gebaut, Pixel-Instruktionen", s.get_editor_property("num_pixel_shader_instructions"))


def hoehenkarte(p):
    if eal.does_asset_exist(p): r = eal.load_asset(p)
    else:
        d, n = p.rsplit("/", 1); r = AT.create_asset(n, d, unreal.TextureRenderTarget2D, unreal.TextureRenderTargetFactoryNew())
    r.set_editor_property("size_x", 1024); r.set_editor_property("size_y", 1024)
    r.set_editor_property("render_target_format", unreal.TextureRenderTargetFormat.RTF_R32F)
    r.set_editor_property("clear_color", unreal.LinearColor(1.0e7, 0, 0, 1))
    try: r.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); r.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    except Exception as e: log("address", e)
    eal.save_loaded_asset(r); log("RT", p); return r


CODE_BAMBUS = r"""
float4 A = MaterialCollection0.Vectors[0], W = MaterialCollection0.Vectors[1];
float H = A.x, T = A.y, G = A.z;
if (H < 0.001) return float3(0, 0, 0);
float3 p = WP * 0.01;
float z = max(p.z - BZ, 0.0);                       // m über der Kübelerde
float hn = saturate(z / max(HL, 0.1));
float sp = length(W.xy); float2 wd = W.xy / max(sp, 0.01);
float ph = dot(p.xy, float2(0.37, 0.53));           // jeder Horst etwas anders
float lean = 0.075 * saturate(sp / 13.0) * (0.55 + 0.9 * G);
float osc = (0.030 + 0.035 * G) * sin(T * 3.46 + ph) + 0.014 * sin(T * 8.2 + ph * 2.3) + 0.010 * G * sin(T * 13.7 + ph * 3.1);
float b = (lean + osc) * hn * hn * HL;              // Auslenkung (m) an dieser Höhe
float2 quer = float2(-wd.y, wd.x);
float3 off = float3(wd * b + quer * 0.25 * osc * hn * hn * HL * sin(T * 1.9 + ph), -0.5 * b * b / max(z, 0.3));
// Blätter flattern
float fl = FL * (0.4 + 0.9 * G) * hn;
off += fl * float3(sin(T * 17.0 + dot(p, float3(4.1, 3.3, 5.7))), sin(T * 15.0 + dot(p, float3(3.7, 5.1, 2.9))), 0.8 * sin(T * 19.0 + dot(p, float3(5.3, 2.7, 4.4))));
return off * 100.0 * H;
"""


def bambus_material(name, coll):
    p = D + "/" + name
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", True)
    X = lambda c, x, y: MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y); Lk = MEL.connect_material_expressions
    def sp_(n, v, y):
        e = X("ScalarParameter", -700, y); e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", v); return e
    bc = X("VectorParameter", -700, -300); bc.set_editor_property("parameter_name", "BaseColorFactor"); bc.set_editor_property("default_value", unreal.LinearColor(0.16, 0.3, 0.07, 1))
    MEL.connect_material_property(bc, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(sp_("RoughnessFactor", 0.55, -150), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(sp_("MetallicFactor", 0.0, -80), "", unreal.MaterialProperty.MP_METALLIC)
    wp = X("WorldPosition", -700, 100)
    cp = X("CollectionParameter", -700, 160); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "V0")
    c = X("Custom", -350, 150); c.set_editor_property("code", CODE_BAMBUS); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    I = []
    for n_ in ("WP", "BZ", "HL", "FL", "MPC"): ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_, e in (("WP", wp), ("BZ", sp_("Basis", 0.85, 220)), ("HL", sp_("Laenge", 3.2, 280)), ("FL", sp_("Flattern", 0.0, 340)), ("MPC", cp)):
        if not Lk(e, "", c, n_): log("Bambus nicht verbunden", n_)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    s_ = MEL.get_statistics(m); log(name, "gebaut, Vertex-Instruktionen", s_.get_editor_property("num_vertex_shader_instructions"))


def ton():
    p = D + "/S_Schneesturm"
    t = unreal.AssetImportTask(); t.set_editor_property("filename", WAV); t.set_editor_property("destination_path", D)
    t.set_editor_property("destination_name", "S_Schneesturm"); t.set_editor_property("replace_existing", True); t.set_editor_property("automated", True); t.set_editor_property("save", False)
    AT.import_asset_tasks([t])
    s = eal.load_asset(p)
    if s:
        s.set_editor_property("looping", True)
        try: s.set_editor_property("virtualization_mode", unreal.VirtualizationMode.PLAY_WHEN_SILENT)
        except Exception as e: log("Virtualisierung", e)
        eal.save_loaded_asset(s); log("S_Schneesturm", s.get_editor_property("duration"))
    else: log("Ton-Import FEHLT", t.get_editor_property("imported_object_paths"))


try:
    log("BlendableLocation", [n for n in dir(unreal.BlendableLocation) if n.startswith("BL_")])
    BL = unreal.BlendableLocation
    vor_tr = getattr(BL, "BL_SCENE_COLOR_BEFORE_DOF", None)
    vor_bloom = getattr(BL, "BL_SCENE_COLOR_BEFORE_BLOOM", None)
    log("Orte", vor_tr, vor_bloom)
    coll = mpc(D + "/MPC_Schnee")
    hm = hoehenkarte(D + "/RT_SchneeHoehe")
    material("M_PP_SchneeDecke", CODE_DECKE, vor_tr, coll, hm)
    material("M_PP_Schnee", CODE_STURM, vor_bloom, coll)
    bambus_material("M_Bambus_Wind", coll)
    ton()
except Exception: log("FEHLER", traceback.format_exc())
log("ENDE"); unreal.SystemLibrary.quit_editor()

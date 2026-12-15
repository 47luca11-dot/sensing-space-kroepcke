# datensturm_bau.py (09.12.): Punktwolken-Sturm (Taste Ä) des Kröpcke-Spiels. Ersetzt den Schneesturm (Platzhalter).
# Im Sturm bleibt nur ein kleiner Radius um die Kamera echt: dahinter zerfallen die Oberflächen in Splats (Punkte einer Punktwolke),
# die Splats lösen sich ab und werden vom Wind verweht; ganz hinten ist nur noch dunkler Leerraum mit treibenden Datenpunkten.
# Die Laufzeit (spiel/datensturm.py) zeichnet dort auch keine Meshes mehr (Cull-Distanz) -> der Sturm spart Rechenzeit.
#  - M_PP_Datensturm (vor DOF, HDR): Splat-Raster im Weltraum (Zellen C m) aus der Szenentiefe, Auflösungsfront mit Rauschen,
#    abgelöste Splats fliegen in 4 Lagen mit dem Wind (Rückwärtssuche über 2 Schritte), Leerraum + Datenpunkte.
#  - M_PP_Stoerung (nach Tonemapping): Rauschen, Zeilenrisse, Blockfehler (Kopie, RGB-Versatz, Quantisierung, Codec-Stau),
#    Datamosh der Spielfigur (Makroblöcke der Figur werden vom Bildfluss mitgeschleppt), tote Pixel.
#  - M_GS2S_<Name>: Sturm-Variante der Figuren-Splats (gs2_mat.py + Sturm-Code): ein Teil der Splats löst sich und weht weg,
#    Glitch-Bänder. Zweite Parametersammlung MPC_Datensturm über Custom-Eingänge ST/SW (Knochen bleiben MaterialCollection0).
#  - S_Datenstoerung: digitales Störgeräusch (Scripts/schnee/stoer_ton.py im Kröpcke-Projekt).
# MPC_Datensturm:
#   V0 (Anteil, Zeit, Böe, R0 m)  V1 (Wind m/s xyz, R1 m)  V2 (Leerraum rgb Bildschirmwert, Zelle m)  V3 (Front-Versatz m xyz, -)
#   V4 (Rauschen, Stoß, Mosh, Seed)  V5 (Figur m xyz, Tempo m/s)  V6 Figur (Anteil, Zeit, Flug-Anteil, Glitch)  V7 Figur (Wind cm/s xyz, -)
#   V8 (Frame-dt, -, -, -)
# Bauen: PowerShell gs2_lauf_schnee.ps1 datensturm_bau.py, dann Content/Spiel/Datensturm und Content/Figuren/_Splat/GS2S nach KroepckeUE kopieren.
import unreal, time, traceback, os, sys, json
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\gs2_log.txt"; T0 = time.time()
WAV = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\datensturm\S_Datenstoerung.wav"
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
# Versionsordner: der laufende Editor hält geladene Pakete gesperrt, daher baut jeder neue Stand in einen neuen Unterordner (VER auch in spiel/datensturm.py)
VER = "v4"
D = "/Game/Spiel/Datensturm/" + VER; DG = "/Game/Figuren/_Splat/GS2"; DS = "/Game/Figuren/_Splat/GS2S/" + VER
NAMEN = os.environ.get("GS_NAMEN", "Luca1 Luca2 Mo Carlos").split()
open(LOG, "w").close()
sys.path.insert(0, R + r"\Scripts"); sys.dont_write_bytecode = True


def log(*a):
    with open(LOG, "a", encoding="utf-8") as f: f.write("%6.1f  " % (time.time() - T0) + " ".join(map(str, a)) + "\n")


HILF = r"""
struct Hlp {
  float h13(float3 p) { p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float3 h33(float3 p) { p = frac(p * float3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return frac((p.xxy + p.yxx) * p.zyx); }
  float vn(float3 p) {
    float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h13(i), h13(i + float3(1, 0, 0)), f.x), lerp(h13(i + float3(0, 1, 0)), h13(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(h13(i + float3(0, 0, 1)), h13(i + float3(1, 0, 1)), f.x), lerp(h13(i + float3(0, 1, 1)), h13(i + float3(1, 1, 1)), f.x), f.y), f.z);
  }
  // Weltpunkt (m) -> Viewport-UV; hinter der Kamera (-1,-1)
  float2 proj(float3 Pm, float3 ro) {
    float4 c = mul(float4(View.TranslatedWorldCameraOrigin + (Pm - ro) * 100.0, 1.0), View.TranslatedWorldToClip);
    if (c.w < 1.0) return float2(-1.0, -1.0);
    return float2(c.x / c.w * 0.5 + 0.5, 0.5 - c.y / c.w * 0.5);
  }
  bool drin(float2 v) { return v.x > 0.0 && v.y > 0.0 && v.x < 1.0 && v.y < 1.0; }
  float3 farbe(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 14), 14, false).rgb; }
  float tiefe(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 1), 1, false).r; }
  float ctiefe(float2 v) { return SceneTextureLookup(ViewportUVToSceneTextureUV(v, 13), 13, false).r; }
  // Auflösungsgrad 0 (echt) .. 1 (weg) am Weltpunkt P im Abstand t; Front wogt mit Rauschen, das mit dem Wind treibt
  float front(float3 P, float t, float3 off, float R0, float R1) {
    float3 q = P - off;
    float n = 0.65 * vn(q * 0.16) + 0.35 * vn(q * 0.6 + 7.1);
    float r0 = R0 * (0.6 + 0.8 * n), r1 = max(R1 * (0.8 + 0.4 * n), r0 + 2.0);
    return saturate((t - r0) / (r1 - r0));
  }
  // Zellgröße (m) so, dass eine Zelle PX Pixel breit ist; auf Zweierpotenzen von 4 mm gerastert (bleibt an der Welt kleben), fr = Überblendung zur nächsten Stufe
  float zelle(float mpp, float PX, out float fr) {
    float lg = log2(max(mpp * PX, 0.004) / 0.004); float l0 = floor(lg); fr = lg - l0; return 0.004 * exp2(l0);
  }
  // ein weicher Splat je Zelle: Abstand quer zum Blick, Gauß-Abfall (Breite sg in Zellen); gl = Glimmen kurz vor dem Ablösen
  float punkt(float3 P, float3 rd, float C, float kw, float sg, out float gl) {
    float3 ci = floor(P / C);
    float3 cc = (ci + 0.5 + (h33(ci + 17.0) - 0.5) * 0.6) * C;
    float3 v = cc - P; v -= rd * dot(v, rd);
    float rr = length(v) / C;
    float hc = h13(ci * 1.31 + 5.7);
    float lebt = step(kw, hc);
    gl = exp(-pow((hc - kw) / 0.04, 2.0)) * lebt * saturate(kw * 8.0);
    return exp(-rr * rr / (2.0 * sg * sg)) * lebt;
  }
  // Anteil der Zellen, die schon weg sind: erst zerfällt die Fläche in einzelne Splats (f < 0.25), danach verschwinden sie
  float weg(float f) { return saturate((f - 0.25) / 0.75) * 1.05; }
};
Hlp h;
"""

# ---------------- Welt zerfällt in Splats (vor DOF, HDR, nicht vorbelichtet) ----------------
CODE_WELT = HILF + r"""
float4 A = MaterialCollection0.Vectors[0], W = MaterialCollection0.Vectors[1], VC = MaterialCollection0.Vectors[2], O = MaterialCollection0.Vectors[3];
float3 col = SC.rgb;
if (A.x < 0.001) return col;
float T = A.y, R0 = A.w, R1 = W.w, C = max(VC.w, 0.03);
float3 ro = CP * 0.01, rd = normalize(-CV), fw = View.ViewForward;
float cosv = max(dot(rd, fw), 0.05);
bool sky = SD.r > 1.0e7;
float t = sky ? 1.0e5 : SD.r * 0.01 / cosv;
float pa = max(length(ddx(rd)), 1.0e-5);                       // Winkel je Pixel
float3 P = ro + rd * t;
float3 off = O.xyz;
// ---- Leerraum: dunkler Dunst, oben dunkler, wogt langsam ----
float3 lv = VC.rgb * EA;
float3 leer = lv * (1.25 - 0.7 * saturate(rd.z * 2.5 + 0.1)) * (0.7 + 0.6 * h.vn(rd * 5.0 + off * 0.02 + float3(0.0, 0.0, T * 0.07)));
// ---- Datenpunkte im Leerraum: 3 Schalen, treiben mit dem Wind, Farbe von irgendeinem Bildpunkt ----
float3 pkt = 0;
[unroll] for (int s = 0; s < 3; s++) {
  float Dk = R1 * (0.5 + 0.5 * s);
  if (Dk < t) {
    float Ck = Dk * (0.011 + 0.004 * s);
    float3 Pk = ro + rd * Dk - off * (2.5 + 1.5 * s);
    float3 ck = floor(Pk / Ck);
    float3 jk = h.h33(ck + s * 31.7);
    float3 mk = (ck + 0.2 + 0.6 * jk) * Ck;
    float pk = h.h13(ck * 0.71 + s);
    if (pk < 0.22) {
      float dk = length(Pk - mk) / Ck;
      float br = saturate((0.09 - dk) / max(pa * Dk / Ck, 0.03) + 0.5);
      float3 cs = h.farbe(frac(jk.xy * 7.13 + pk));
      pkt += br * (cs * 0.8 + lv * 0.7) * (0.4 + 0.8 * frac(pk * 13.7 + T * (0.4 + jk.z)));
    }
  }
}
// ---- feste Splats auf den Oberflächen: Fläche verblasst fleckig, übrig bleibt eine feine Punktwolke, die nach außen ausdünnt ----
float f = sky ? 1.0 : h.front(P, t, off, R0, R1);
float3 res = col;
if (f > 0.0) {
  float fr; float Cz = h.zelle(pa * t, C, fr);
  float kw = h.weg(f), sg = lerp(0.26, 0.15, saturate(f * 1.5));
  float g0, g1;
  float a0 = h.punkt(P, rd, Cz, kw, sg, g0), a1 = h.punkt(P, rd, Cz * 2.0, kw, sg, g1);
  float a = lerp(a0, a1, fr), gl = lerp(g0, g1, fr);
  float geist = 1.0 - smoothstep(0.0, 0.32, f + 0.18 * (h.vn(P * 1.7 + off * 0.1) - 0.5));   // geschlossene Fläche löst sich fleckig auf
  float3 sc = col * (1.12 + 1.4 * gl) + lv * gl * 2.0;
  res = lerp(leer + pkt, col, geist);
  res = lerp(res, sc, a * (1.0 - geist));
}
// ---- abgelöste Splats fliegen mit dem Wind (4 Lagen mit versetztem Alter, Rückwärtssuche) ----
float best = 1.0e9; float4 fl = 0;
[loop] for (int k = 0; k < 4; k++) {
  float age = frac(T * 0.3 + k * 0.25 + 0.13);
  float sec = age * 3.3;
  float3 Db = W.xyz * (0.5 * sec * min(1.0, sec / 1.3)) + float3(0.0, 0.0, 0.45 * sec);
  float tg = sky ? 0.5 * (R0 + R1) : min(t, R1 * 1.3);
  float3 X = ro + rd * tg; float3 Dc = Db;
  [unroll] for (int it = 0; it < 2; it++) {
    float2 us = h.proj(X - Dc, ro);
    if (!h.drin(us)) break;
    float ds = h.tiefe(us);
    if (ds > 1.0e7) break;
    float3 rds = normalize(X - Dc - ro);
    float ts = ds * 0.01 / max(dot(rds, fw), 0.05);
    float3 Ps = ro + rds * ts;
    float fs = h.front(Ps, ts, off, R0, R1);
    float frs; float Cs = h.zelle(pa * ts, C, frs) * 2.0;
    float3 cs_ = floor(Ps / Cs);
    float hcs = h.h13(cs_ * 1.31 + 5.7);
    float ab = h.weg(fs) - hcs;                                   // > 0: abgelöst; nur frisch abgelöste fliegen (Band 0..0.45)
    if (ab <= 0.0 || ab > 0.45 || (int)floor(h.h13(cs_ * 2.17 + 1.3) * 4.0) != k) break;
    float m = 0.6 + 0.8 * h.h13(cs_ + 9.1);
    float3 jt2 = h.h33(cs_ + 17.0) - 0.5;
    float3 ccs = (cs_ + 0.5 + jt2 * 0.6) * Cs;
    float3 sw = (h.h33(cs_ + 3.3) - 0.5) * 1.6 * sec;
    Dc = Db * m + sw;
    float3 Q = ccs + Dc;
    float tq = length(Q - ro);
    float ang = length((Q - ro) / tq - rd);
    float rad = 0.3 * Cs * (1.0 - 0.45 * age) / tq;
    if (ang < rad + pa) {
      if (tq < t + 0.3 && tq < best) {
        best = tq;
        float al = saturate((rad - ang) / pa + 0.5) * smoothstep(0.0, 0.06, age) * (1.0 - smoothstep(0.55, 1.0, age));
        float2 uc2 = h.proj(ccs, ro);
        fl = float4((h.drin(uc2) ? h.farbe(uc2) : lv) * (1.1 + 0.6 * (1.0 - age)), al);
      }
      break;
    }
    X = ro + rd * tq;
  }
}
res = lerp(res, fl.rgb, fl.a);
return res;
"""

# ---------------- Transluzenz nach DOF (Glas usw.) löst sich mit auf; die Figur (Splats, Custom Depth) bleibt ----------------
CODE_TRANS = HILF + r"""
float4 A = MaterialCollection0.Vectors[0], W = MaterialCollection0.Vectors[1], O = MaterialCollection0.Vectors[3];
float4 tr = SC;
if (A.x < 0.001) return tr;
float3 ro = CP * 0.01, rd = normalize(-CV);
float cosv = max(dot(rd, View.ViewForward), 0.05);
bool sky = SD.r > 1.0e7;
float t = sky ? 1.0e5 : SD.r * 0.01 / cosv;
bool fig = CDX.r < SD.r - 3.0 && CDX.r < 1.0e5;
// Figur auch über ihre Lage erkennen (Kapsel um die Spielfigur), denn die Splats ragen über den Custom-Depth-Körper hinaus
float4 FP = MaterialCollection0.Vectors[5];
float2 d2 = rd.xy, w2 = FP.xy - ro.xy;
float sp = max(dot(w2, d2) / max(dot(d2, d2), 1e-5), 0.0);
float hz = ro.z + rd.z * sp;
if (length(ro.xy + d2 * sp - FP.xy) < 0.7 && hz > FP.z - 1.1 && hz < FP.z + 1.15 && sp < t + 0.5) fig = true;
float f = sky ? 1.0 : h.front(ro + rd * t, t, O.xyz, A.w, W.w);
float k = fig ? 1.0 : 1.0 - smoothstep(0.08, 0.45, f);
return float4(tr.rgb * k, lerp(1.0, tr.a, k));
"""

# ---------------- Digitale Störungen + Datamosh der Figur (nach Tonemapping, Bildschirmwerte) ----------------
CODE_STOER = HILF + r"""
float4 A = MaterialCollection0.Vectors[0], N4 = MaterialCollection0.Vectors[4], D8 = MaterialCollection0.Vectors[8];
float2 vuv = UV;
float3 o0 = h.farbe(vuv);
if (A.x < 0.001) return o0;
float T = A.y, a = A.x;
float N = N4.x * a, B = N4.y * a, MO = N4.z * a, SEED = N4.w;
float2 px = vuv * VS, ip = 1.0 / VS;
float2 uv = vuv;
// 1) Zeilenriss: Bänder springen seitlich (12 Hz)
float ep = floor(T * 12.0 + SEED);
float bandH = 3.0 + 45.0 * h.h13(float3(ep, 1.7, SEED));
float rb = floor(px.y / bandH);
if (h.h13(float3(rb, ep, 3.1)) < 0.015 * N + 0.12 * B) uv.x += (h.h13(float3(rb, ep, 7.7)) - 0.5) * (0.03 + 0.2 * B);
// 2) Blockfehler, jeder Block in eigenem Takt
float bs = max(16.0, round(VS.y / 30.0));
float2 bi = floor(px / bs);
float hb0 = h.h13(float3(bi, 11.3 + SEED));
float eb = floor(T * (3.0 + 7.0 * hb0) + hb0 * 9.0);
float hb = h.h13(float3(bi, eb + 0.37));
float typ = h.h13(float3(bi * 1.7, eb + 4.1));
bool bug = hb < 0.010 * N + 0.06 * B;
if (bug && typ < 0.3) uv = (floor(h.h33(float3(bi, eb)).xy * VS / bs) * bs + frac(px / bs) * bs) * ip;   // Block aus einem anderen Bildteil
if (bug && typ >= 0.85) uv.y = (bi.y * bs + 1.0) * ip.y;                                                 // Codec-Stau: oberste Zeile gestreckt
uv = clamp(uv, ip, 1.0 - ip);
// 3) Farbe mit RGB-Versatz
float sp = (bug && typ >= 0.3 && typ < 0.6 ? 6.0 + 20.0 * hb0 : 0.0) + B * 6.0 + N * 1.2;
float3 c;
c.r = h.farbe(clamp(uv + float2(sp, 0.0) * ip, ip, 1.0 - ip)).r;
c.g = h.farbe(uv).g;
c.b = h.farbe(clamp(uv - float2(sp, 0.3 * sp) * ip, ip, 1.0 - ip)).b;
// 4) Datamosh der Figur: Makroblöcke; ein Block zeigt die Figur, wenn stromaufwärts (Bildfluss x Schleppzeit) Figur liegt
if (MO > 0.001) {
  float mbp = max(8.0, round(VS.y / 68.0));
  float2 mi = floor(px / mbp);
  float2 mc = min((mi + 0.5) * mbp * ip, 1.0 - ip);
  float bd = min(h.tiefe(mc), 2.0e6);
  float4 pq = mul(float4(mc.x * 2.0 - 1.0, 1.0 - mc.y * 2.0, ConvertToDeviceZ(bd), 1.0), View.ClipToPrevClip);
  float2 puv = float2(pq.x / pq.w * 0.5 + 0.5, 0.5 - pq.y / pq.w * 0.5);
  float DT = clamp(D8.x, 0.004, 0.1);
  float2 mv = (puv - mc) / DT;
  float tq = floor(T * 1.3 + SEED);
  float hz = h.h13(float3(floor(mi / float2(5.0, 3.0)), tq + 2.2));
  float2 rdir = normalize(h.h33(float3(tq, 5.5, SEED)).xy - 0.5 + 1.0e-4);
  mv += rdir * (0.15 + 0.45 * hz) * (0.25 + B);                    // eigener Fluss, auch im Stand
  float ml = length(mv); if (ml > 3.0) { mv *= 3.0 / ml; ml = 3.0; }
  float hm = h.h13(float3(mi, floor(T * 3.0 + h.h13(float3(mi, 2.0 + SEED)) * 4.0)));
  float tau = MO * (0.12 + 0.5 * hm) * (0.6 + 0.8 * hz);
  float2 dir = ml > 1.0e-4 ? mv / ml : float2(1.0, 0.0), nrm = float2(-dir.y, dir.x);
  float2 rel = (vuv - mc) * VS;
  float cdm = h.ctiefe(mc);
  bool selbst = cdm < bd - 3.0 && cdm < 2500.0;
  [unroll] for (int k = 1; k <= 6; k++) {
    float2 su = mc + mv * tau * (k / 6.0);
    if (!h.drin(su)) break;
    float cd = h.ctiefe(su), sd = h.tiefe(su);
    if (cd < sd - 3.0 && cd < 2500.0) {
      float st = lerp(1.0, 0.35, saturate(ml * tau * 6.0));
      float2 rel2 = dir * dot(rel, dir) * st + nrm * dot(rel, nrm);
      float3 cm = h.farbe(clamp(su + rel2 * ip, ip, 1.0 - ip));
      float3 tr = 0;
      [unroll] for (int j = 1; j <= 3; j++) tr += h.farbe(clamp(su + rel2 * ip + mv * tau * (j * 0.07), ip, 1.0 - ip));
      c = lerp(c, lerp(cm, tr / 3.0, 0.3), (k == 1 && selbst) ? 0.6 : 0.92 - k * 0.06);
      break;
    }
  }
  if (selbst && hm < 0.25 * MO) c = h.farbe(clamp(vuv + dir * mbp * (1.0 + 2.0 * hm) * ip, ip, 1.0 - ip));   // Block in der Figur verrutscht
}
// 5) Quantisierung mit Grün/Magenta-Stich
if (bug && typ >= 0.6 && typ < 0.85) { c = floor(c * 4.0 + 0.5) / 4.0; c *= (frac(hb0 * 7.0) > 0.5 ? float3(0.6, 1.25, 0.7) : float3(1.25, 0.6, 1.2)); }
// 6) Rauschen, Zeilen, rollender Balken, tote Pixel
float g1 = h.h13(float3(px, frac(T * 13.37) * 997.0)) - 0.5;
float3 g3 = h.h33(float3(px * 1.3, frac(T * 7.77) * 613.0)) - 0.5;
c += (g1 * 0.11 + g3 * 0.06) * (0.3 + N);
c *= 1.0 - 0.06 * N * step(0.5, frac(px.y * 0.5));
c *= 1.0 + 0.10 * N * exp(-pow((frac(vuv.y * 0.8 - T * 0.11) - 0.5) * 9.0, 2.0));
float sk = h.h13(float3(floor(px / 2.0), floor(T * 20.0) + 0.5));
if (sk < 0.00006 * N + 0.0015 * B) c = frac(sk * 7919.0) > 0.5 ? float3(1.0, 1.0, 1.0) : float3(0.0, 0.0, 0.0);
return max(c, 0.0);
"""


def mpc(p, n=9):
    c = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(p.rsplit("/", 1)[1], p.rsplit("/", 1)[0], unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    v = list(c.get_editor_property("vector_parameters"))
    if len(v) != n:
        v = []
        for i in range(n):
            e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "V%d" % i); e.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 0)); v.append(e)
        c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c)
    log("MPC", p, len(v)); return c


def pid(coll, name):
    for e in coll.get_editor_property("vector_parameters"):
        if str(e.get_editor_property("parameter_name")) == name: return e.get_editor_property("id")
    raise KeyError(name)


def pp_material(name, code, ort, coll, alpha=False):
    p = D + "/" + name
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", ort)
    try: m.set_editor_property("blendable_output_alpha", alpha)
    except Exception: pass
    X = lambda c, y: MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -900, y); Lk = MEL.connect_material_expressions; pn = {}
    pn["UV"] = X("ScreenPosition", 0); pn["VS"] = X("ViewSize", 60)
    pn["CP"] = X("CameraPositionWS", 140); pn["CV"] = X("CameraVectorWS", 180)
    st = unreal.SceneTextureId
    for i, (k, sid) in enumerate((("SC", st.PPI_POST_PROCESS_INPUT0), ("SD", st.PPI_SCENE_DEPTH))):
        e = X("SceneTexture", 240 + 60 * i); e.set_editor_property("scene_texture_id", sid); pn[k] = e
    cd = X("SceneTexture", 400); cd.set_editor_property("scene_texture_id", st.PPI_CUSTOM_DEPTH); pn["CDX"] = cd     # nur, damit Custom Depth gebunden ist
    ea = X("EyeAdaptationInverse", 500); c1 = X("Constant", 540); c1.set_editor_property("r", 1.0)
    en = MEL.get_material_expression_input_names(ea); Lk(c1, "", ea, en[0]); Lk(c1, "", ea, en[1]); pn["EA"] = ea
    cp = X("CollectionParameter", 700); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "V0")
    try: cp.set_editor_property("parameter_id", pid(coll, "V0"))
    except Exception as e: log("MPC-Id", e)
    pn["MPC"] = cp
    c = X("Custom", -300); c.set_editor_property("code", code); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4 if alpha else unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    namen = list(pn); I = []
    for n_ in namen: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_ in namen:
        aus = "ViewportUV" if n_ == "UV" else ("Color" if n_ in ("SC", "SD", "CDX") else "")
        if not Lk(pn[n_], aus, c, n_) and not Lk(pn[n_], "", c, n_): log("nicht verbunden", name, n_)
    if alpha:
        for k_, kan, mp in (("rgb", (True, True, True, False), unreal.MaterialProperty.MP_EMISSIVE_COLOR), ("a", (False, False, False, True), unreal.MaterialProperty.MP_OPACITY)):
            mk = X("ComponentMask", 900 if k_ == "rgb" else 960)
            for ch, v in zip("rgba", kan): mk.set_editor_property(ch, v)
            Lk(c, "", mk, ""); MEL.connect_material_property(mk, "", mp)
    else: MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    s = MEL.get_statistics(m); log(name, "gebaut, Pixel-Instruktionen", s.get_editor_property("num_pixel_shader_instructions"))


# ---------------- Glas im Sturm: wie M_KroepckeGlas (Kröpcke/PBR, Scripts/glas.py), zerfällt aber selbst in Splats ----------------
# Ein Bildschirm-Effekt nach DOF kann Glas und Figur nicht trennen (beide transluzent), darum tauscht der Sturm die Glas-Slots gegen dieses Material.
# Oberflächen-Material: ohne die Szenentextur-Helfer (SceneTextureLookup gibt es nur in Postprocess-Materialien)
HILF_FLAECHE = chr(10).join(z for z in HILF.splitlines() if "SceneTextureLookup" not in z)
CODE_GLAS = HILF_FLAECHE + r"""
float4 A = MaterialCollection0.Vectors[0], W = MaterialCollection0.Vectors[1], VC = MaterialCollection0.Vectors[2], O = MaterialCollection0.Vectors[3];
if (A.x < 0.001) return 1.0;
float3 P = WP * 0.01, ro = CP * 0.01;
float t = length(P - ro), C = max(VC.w, 0.03);
float f = h.front(P, t, O.xyz, A.w, W.w);
if (f <= 0.0) return 1.0;
float mpp = max(length(ddx(P)), length(ddy(P)));
float fr; float Cz = h.zelle(mpp, C, fr);
float kw = h.weg(f), sg = lerp(0.26, 0.15, saturate(f * 1.5));
float3 rd = normalize(P - ro);
float g0, g1;
float a = lerp(h.punkt(P, rd, Cz, kw, sg, g0), h.punkt(P, rd, Cz * 2.0, kw, sg, g1), fr);
float geist = 1.0 - smoothstep(0.0, 0.32, f + 0.18 * (h.vn(P * 1.7 + O.xyz * 0.1) - 0.5));
return max(geist, a);
"""

def glas_material(coll):
    name = "M_KroepckeGlasSturm"; p = D + "/" + name
    m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("two_sided", True)
    try: m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    except Exception as e: log("Glas Licht", e)
    X = lambda c, x, y: MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y); Lk = MEL.connect_material_expressions
    def sp(n_, v, y):
        e = X("ScalarParameter", -900, y); e.set_editor_property("parameter_name", n_); e.set_editor_property("default_value", v); return e
    tint = X("VectorParameter", -900, -200); tint.set_editor_property("parameter_name", "Tint"); tint.set_editor_property("default_value", unreal.LinearColor(0.05, 0.07, 0.08, 1))
    op = sp("Opacity", 0.35, 0); rg = sp("Roughness", 0.04, 100); spc = sp("Specular", 1.0, 200); met = sp("Metallic", 0.0, 300)
    fr = X("Fresnel", -900, 400); fr.set_editor_property("exponent", 4.0); fr.set_editor_property("base_reflect_fraction", 0.04)
    lp = X("LinearInterpolate", -600, 0); one = X("Constant", -750, 60); one.set_editor_property("r", 0.95)
    Lk(op, "", lp, "A"); Lk(one, "", lp, "B"); Lk(fr, "", lp, "Alpha")
    pn = {"WP": X("WorldPosition", -900, 600), "CP": X("CameraPositionWS", -900, 660)}
    cp = X("CollectionParameter", -900, 720); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "V0")
    try: cp.set_editor_property("parameter_id", pid(coll, "V0"))
    except Exception: pass
    pn["MPC"] = cp
    c = X("Custom", -600, 600); c.set_editor_property("code", CODE_GLAS); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    I = []
    for n_ in pn: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
    c.set_editor_property("inputs", I)
    for n_ in pn:
        if not Lk(pn[n_], "", c, n_): log("Glas nicht verbunden", n_)
    mu = X("Multiply", -300, 100); Lk(lp, "", mu, "A"); Lk(c, "", mu, "B")
    P_ = unreal.MaterialProperty
    MEL.connect_material_property(tint, "RGB", P_.MP_BASE_COLOR); MEL.connect_material_property(mu, "", P_.MP_OPACITY)
    MEL.connect_material_property(rg, "", P_.MP_ROUGHNESS); MEL.connect_material_property(spc, "", P_.MP_SPECULAR); MEL.connect_material_property(met, "", P_.MP_METALLIC)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    s = MEL.get_statistics(m); log(name, "gebaut, Pixel-Instruktionen", s.get_editor_property("num_pixel_shader_instructions"))


# ---------------- Figuren-Splats im Sturm ----------------
STURM_GEM = r"""
float4 SA = ST, SB = SW;                                                               // SA = (Anteil, Zeit, Flug-Anteil, Glitch), SB = Wind cm/s
float FL = 0.0, AG = 0.0;
if (SA.x > 0.005) {
    float hs = frac(sin(si * 0.9173 + 5.31) * 43758.5453);
    if (hs < SA.z * SA.x) { FL = 1.0; AG = frac(SA.y * (0.3 + 0.45 * hz2) + hz3 * 5.7 + hs * 13.1); }
}
float gsd2 = floor(SA.y * 11.0);
float gb2 = SA.w > 0.001 ? frac(sin(band * 3.11 + gsd2 * 1.73 + 0.37) * 43758.5453) : 1.0;
"""
STURM_WPO = r"""
if (FL > 0.5) {                                                                        // Splat fliegt: beschleunigt mit dem Wind, steigt, wirbelt
    float tt = AG * 2.4;
    float3 sw = float3(sin(hz1 * 40.0 + tt * 3.1), cos(hz2 * 40.0 + tt * 2.3), sin(hz3 * 40.0 + tt * 1.7)) * 30.0 * AG;
    ctr += SB.xyz * (tt * (0.2 + 0.45 * AG)) + float3(0.0, 0.0, 70.0 * AG * (0.3 + hz1)) + sw;
}
if (gb2 < 0.3 * SA.w) ctr += Rw * (frac(sin(band * 7.7 + gsd2 * 3.3) * 4375.85) - 0.5) * 45.0 * SA.w;   // Glitch: Bänder springen seitlich
"""
STURM_FARBE = r"""
if (SA.x > 0.005) {
    if (FL > 0.5) { al *= 1.0 - smoothstep(0.5, 1.0, AG); res = lerp(res, res * 1.4 + 0.05, AG); }
    if (gb2 < 0.3 * SA.w) res = frac(band * 0.53) > 0.5 ? res.gbr : res * float3(1.3, 0.7, 1.2);
}
return float4(res, al);
"""


def gs2s_code(GM):
    w0 = GM.GEM.replace("%s", "return Ow - Dw;"); f0 = GM.GEM.replace("%s", "return float4(0, 0, 0, 0);")
    assert GM.WPO.startswith(w0) and GM.FARBE.startswith(f0), "gs2_mat: WPO/FARBE beginnen nicht mit GEM"
    wr, fr = GM.WPO[len(w0):], GM.FARBE[len(f0):]
    a1 = "if (gb < 0.38 * HG)"; a2 = "float2 q = UV0 * 2 - 1, o = q.x * KS * sqrt(l1) * e1 + q.y * KS * sqrt(l2) * e2;"; a3 = "return float4(res, al);"
    for a, s in ((a1, wr), (a2, wr), (a3, fr)): assert s.count(a) == 1, "Anker fehlt/mehrfach: " + a
    wr = wr.replace(a1, STURM_WPO + a1).replace(a2, a2 + "\no *= 1.0 - 0.55 * AG;")
    k = fr.rfind(a3); fr = fr[:k] + STURM_FARBE + fr[k + len(a3):]
    g = GM.GEM + STURM_GEM
    return g.replace("%s", "return Ow - Dw;") + wr, g.replace("%s", "return float4(0, 0, 0, 0);") + fr


def gs2s_bau(GM, p, coll, ds, td, to, tl, nn, zr):
    """wie gs2_mat.bau, aber mit Sturm-Code und den Eingängen ST/SW (MPC_Datensturm V6/V7)"""
    WPO, FARBE = gs2s_code(GM); PIX, OPA = GM.HOLO_PIX, GM.HOLO_OPA
    if len(coll.get_editor_property("vector_parameters")) < 195:      # ältere Figuren-MPC ohne B194 (Hologramm): fester Wert statt Index 194
        WPO, FARBE, PIX, OPA = [x.replace("MaterialCollection0.Vectors[194]", "float4(0.0, 0.0, 1.0, 0.0)") for x in (WPO, FARBE, PIX, OPA)]
        log(p, "MPC ohne B194 -> Hologramm-Werte fest")
    d, n = p.rsplit("/", 1); m = eal.load_asset(p) if eal.does_asset_exist(p) else AT.create_asset(n, d, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    for k, v in (("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT), ("shading_model", unreal.MaterialShadingModel.MSM_UNLIT), ("two_sided", True), ("enable_responsive_aa", True)):
        try: m.set_editor_property(k, v)
        except Exception as e: log("Hinweis", k, e)
    src = eal.load_asset(DG + "/M_GS2_" + n.replace("M_GS2S_", ""))
    for k in ("translucency_pass", "allow_translucent_custom_depth_writes", "used_with_static_lighting"):
        try: m.set_editor_property(k, src.get_editor_property(k))
        except Exception: pass
    E = unreal; X = lambda c, y: MEL.create_material_expression(m, getattr(E, "MaterialExpression" + c), -1400, y)
    L = MEL.connect_material_expressions; pn = {}

    def sp(n_, v, y):
        e = X("ScalarParameter", y); e.set_editor_property("parameter_name", n_); e.set_editor_property("default_value", v); return e

    def vek(src_, v, y):
        c = X("Constant3Vector", y); c.set_editor_property("constant", E.LinearColor(v[0], v[1], v[2], 0)); t = X("Transform", y + 40)
        t.set_editor_property("transform_source_type", src_); t.set_editor_property("transform_type", E.MaterialVectorCoordTransform.TRANSFORM_WORLD); L(c, "", t, ""); return t
    TS = E.MaterialVectorCoordTransformSource
    for i, (n_, s_, v) in enumerate((("Xw", TS.TRANSFORMSOURCE_LOCAL, (1, 0, 0)), ("Yw", TS.TRANSFORMSOURCE_LOCAL, (0, 1, 0)), ("Zw", TS.TRANSFORMSOURCE_LOCAL, (0, 0, 1)),
                                     ("Rw", TS.TRANSFORMSOURCE_VIEW, (1, 0, 0)), ("Uw", TS.TRANSFORMSOURCE_VIEW, (0, 1, 0)), ("Fw", TS.TRANSFORMSOURCE_VIEW, (0, 0, 1)))):
        pn[n_] = vek(s_, v, i * 100)
    cam = X("CameraPositionWS", 700); wp = X("WorldPosition", 740)
    wp.set_editor_property("world_position_shader_offset", E.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    c0 = X("Constant3Vector", 780); tp = X("TransformPosition", 820); tp.set_editor_property("transform_source_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    tp.set_editor_property("transform_type", E.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); L(c0, "", tp, "")
    for n_, s_ in (("Dw", wp), ("Ow", tp)):
        e = X("Subtract", 860); L(s_, "", e, "A"); L(cam, "", e, "B"); pn[n_] = e
    for i in (0, 1):
        e = X("TextureCoordinate", 900 + 40 * i); e.set_editor_property("coordinate_index", i); pn["UV%d" % i] = e
    for n_, t in (("TD", td), ("TO", to), ("TL", tl)):
        e = X("TextureObjectParameter", 1000); e.set_editor_property("parameter_name", n_); e.set_editor_property("texture", t)
        e.set_editor_property("sampler_type", E.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); pn[n_] = e
    for i, (n_, v) in enumerate((("ZR", zr), ("NN", nn), ("KS", 3.0), ("PX", 0.0006))): pn[n_] = sp(n_, v, 1100 + 40 * i)
    cp = X("CollectionParameter", 1400); cp.set_editor_property("collection", coll); cp.set_editor_property("parameter_name", "B000")
    try: cp.set_editor_property("parameter_id", coll.get_editor_property("vector_parameters")[0].get_editor_property("id"))
    except Exception as e: log("Hinweis MPC-Id", e)
    pn["MPC"] = cp
    for n_, v_ in (("ST", "V6"), ("SW", "V7")):
        e = X("CollectionParameter", 1450); e.set_editor_property("collection", ds); e.set_editor_property("parameter_name", v_)
        try: e.set_editor_property("parameter_id", pid(ds, v_))
        except Exception: pass                            # Id ist geschützt: Name genügt (Schnee-MPC lief genauso)
        pn[n_] = e

    def cus(code, typ, namen):
        c = X("Custom", 0); c.set_editor_property("code", code); c.set_editor_property("output_type", typ); I = []
        for n_ in namen: ci = E.CustomInput(); ci.set_editor_property("input_name", n_); I.append(ci)
        c.set_editor_property("inputs", I)
        for n_ in namen:
            if not L(pn[n_], "", c, n_): log("GS2S nicht verbunden: " + n_)
        return c
    G = ["UV1", "TO", "TD", "ZR", "NN", "Xw", "Yw", "Zw", "Ow", "MPC"]; T = E.CustomMaterialOutputType; P = E.MaterialProperty
    vi = X("VertexInterpolator", 1500); L(cus(FARBE, T.CMOT_FLOAT4, G + ["TL", "ST", "SW"]), "", vi, ""); pn["V"] = vi
    cd = X("SceneTexture", 1540); cd.set_editor_property("scene_texture_id", E.SceneTextureId.PPI_CUSTOM_DEPTH); pn["CD"] = cd; pn["PD"] = X("PixelDepth", 1560); pn["GA"] = sp("Gamma", 1.0, 1580)
    wq = X("WorldPosition", 1640); ob = X("ObjectPositionWS", 1660); rl = X("Subtract", 1680); L(wq, "", rl, "A"); L(ob, "", rl, "B"); pn["RL"] = rl
    fa = cus(PIX, T.CMOT_FLOAT3, ["V", "GA", "MPC", "RL", "UV0"])
    ea = X("EyeAdaptationInverse", 1600); c1 = X("Constant", 1620); c1.set_editor_property("r", 1.0)
    en = MEL.get_material_expression_input_names(ea); L(fa, "", ea, en[0]); L(c1, "", ea, en[1])
    MEL.connect_material_property(ea, "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(cus(OPA, T.CMOT_FLOAT1, ["V", "UV0", "KS", "PD", "CD", "MPC"]), "", P.MP_OPACITY)
    MEL.connect_material_property(cus(WPO, T.CMOT_FLOAT3, G + ["UV0", "Dw", "Rw", "Uw", "Fw", "KS", "PX", "ST", "SW"]), "", P.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(m); eal.save_loaded_asset(m)
    log(n, "gebaut, Vertex-Instruktionen", MEL.get_statistics(m).get_editor_property("num_vertex_shader_instructions"))


def ton():
    if not os.path.exists(WAV): log("WAV fehlt", WAV); return
    t = unreal.AssetImportTask(); t.set_editor_property("filename", WAV); t.set_editor_property("destination_path", D)
    t.set_editor_property("destination_name", "S_Datenstoerung"); t.set_editor_property("replace_existing", True); t.set_editor_property("automated", True); t.set_editor_property("save", False)
    AT.import_asset_tasks([t])
    s = eal.load_asset(D + "/S_Datenstoerung")
    if s:
        s.set_editor_property("looping", True)
        try: s.set_editor_property("virtualization_mode", unreal.VirtualizationMode.PLAY_WHEN_SILENT)
        except Exception as e: log("Virtualisierung", e)
        eal.save_loaded_asset(s); log("S_Datenstoerung", s.get_editor_property("duration"))
    else: log("Ton-Import FEHLT")


try:
    BL = unreal.BlendableLocation
    coll = mpc(D + "/MPC_Datensturm")
    pp_material("M_PP_Datensturm", CODE_WELT, BL.BL_SCENE_COLOR_BEFORE_DOF, coll)
    glas_material(coll)
    pp_material("M_PP_Stoerung", CODE_STOER, BL.BL_SCENE_COLOR_AFTER_TONEMAPPING, coll)
    ton()
    import gs2_mat as GM
    tl = eal.load_asset(DG + "/T_GS2_LUT")
    for N in NAMEN:
        try:
            with open(R + r"\Import\GS2_%s.json" % N) as fj: J = json.load(fj)
            gs2s_bau(GM, DS + "/M_GS2S_" + N, eal.load_asset(DG + "/MPC_GS2_" + N), coll, eal.load_asset(DG + "/T_GS2_%s_D" % N), eal.load_asset(DG + "/T_GS2_%s_O" % N), tl, J["n"], J["zr"])
        except Exception: log("FEHLER Figur", N, traceback.format_exc())
except Exception: log("FEHLER", traceback.format_exc())
log("ENDE"); unreal.SystemLibrary.quit_editor()

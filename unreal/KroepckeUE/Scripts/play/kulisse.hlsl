// M_PP_Kulisse – Browser-Startbildschirm (main.js drawBack/drawFront, ui.css) im Gammaraum nach dem Tonemapping.
// Koordinaten: Rahmen-Pixel 1588x991 wie im Browser.
float3 o = SC.rgb;
if (Kul < 0.5) return o;
float t = KT;
float2 f = (UV - float2(Fx0, Fy0)) * float2(Fsx, Fsy);
float2 cM = float2(794.0, 495.5);
float2 fw = cM + (f - cM - float2(ShX, ShY)) / 1.025;            // #world: translate(shake) scale(1.025)
float2 pb = fw - float2(-Mx * 14.0, -My * 8.0);                  // #bg, #trees, #fxBack (Parallaxe)
float2 pf = fw - float2(-Mx * 26.0, -My * 14.0);                 // #fxFront
float COV = 991.0 / 768.0;
float2 pz = (pb - cM) / 1.04 + cM;
float2 iuv = float2((pz.x + (1376.0 * COV - 1588.0) * 0.5) / COV / 1376.0, pz.y / COV / 768.0);
float wind = 26.0 * t - (18.0 / 0.21) * cos(0.21 * t) - (8.0 / 0.83) * cos(0.83 * t);
// Ebene = Keying-Fläche (grün, M_Kulisse_Ebene). Transluzente Splats (Haarflaum) liegen davor gemischt -> Deckkraft per Keying zurückrechnen
// und auf die Browser-Ebenen setzen (9.12.: vorher harte Maske an der Hüllen-Silhouette). Opake Mesh-Figuren (SD vor CD) bleiben unberührt.
float ebene = (SD > CD - 4.0) ? 1.0 : 0.0;
float3 Kc = 0.5 * (SceneTextureLookup(ViewportUVToBufferUV(float2(0.015, 0.02)), 14, false).rgb + SceneTextureLookup(ViewportUVToBufferUV(float2(0.985, 0.02)), 14, false).rgb);   // Keyfarbe aus den oberen Ecken (dort nur Ebene)
float3 kl = pow(max(Kc, 1e-4), 2.2), cl = pow(max(o, 0.0), 2.2);
float kdl = max(kl.g - max(kl.r, kl.b), 1e-3);
float al = 1.0 - saturate((cl.g - max(cl.r, cl.b)) / kdl);                                   // 0 = reine Ebene, 1 = Figur deckt
float3 Fg = al > 0.004 ? pow(saturate(max(cl - (1.0 - al) * kl, 0.0) / al), 1.0 / 2.2) : float3(0, 0, 0);
Fg.g = lerp(Fg.g, min(Fg.g, max(Fg.r, Fg.b) * 1.04), saturate((1.0 - al) * 4.0));            // Grünstich an Halbtransparenzen weg

if (ebene > 0.5 && al < 0.999) {
  float3 b = Texture2DSample(BG, BGSampler, saturate(iuv)).rgb;
  // ---- ferner Schnee (320 Flocken, z 0.25-0.6) ----
  for (int L1 = 0; L1 < 4; L1++) {
    float z = 0.29 + 0.09 * L1; float cs = 146.0;
    float2 q = pb - float2(wind * z, 34.0 * z * t) + float2(L1 * 53.7, L1 * 91.3);
    float2 ci = floor(q / cs); float2 lc = frac(q / cs);
    float h1 = frac(sin(dot(ci, float2(12.9898, 78.233)) + L1 * 17.0) * 43758.5453);
    float h2 = frac(sin(dot(ci, float2(39.346, 11.135)) + L1 * 7.0) * 24634.6345);
    float2 d = (lc - float2(0.1 + 0.8 * h1, 0.1 + 0.8 * h2)) * cs + float2(cos(1.3 * t + h1 * 6.28) * 14.0 * z / 1.3, 0.0);
    float rr = length(d) / (2.2 * z + 0.6);
    float pr = rr < 0.4 ? lerp(1.0, 0.7, rr / 0.4) : (rr < 1.0 ? lerp(0.7, 0.0, (rr - 0.4) / 0.6) : 0.0);
    b = lerp(b, float3(1, 1, 1), saturate((0.55 * z + 0.25) * pr));
  }
  // ---- Feuerquellen: 5 feste + Brand im Fenster je Explosion ----
  float4 FS[7];
  FS[0] = float4(276.0, 739.7, 0.55, 1); FS[1] = float4(453.1, 716.9, 0.5, 1); FS[2] = float4(968.5, 757.2, 0.6, 1);
  FS[3] = float4(1207.3, 766.6, 0.5, 1); FS[4] = float4(1348.2, 398.9, 0.45, 1);
  float tE0 = t - E0t, tE1 = t - E1t;
  FS[5] = float4(E0x + (frac(E0s * 7.31) * 20.0 - 10.0), E0y + 14.0, 0.45 * E0k, (tE0 > 0.0 && tE0 < E0L) ? saturate((E0L - tE0) / 3.0) * saturate(tE0 * 2.0) : 0.0);
  FS[6] = float4(E1x + (frac(E1s * 7.31) * 20.0 - 10.0), E1y + 14.0, 0.45 * E1k, (tE1 > 0.0 && tE1 < E1L) ? saturate((E1L - tE1) / 3.0) * saturate(tE1 * 2.0) : 0.0);
  // Lichtschein am Boden (additiv)
  for (int i1 = 0; i1 < 7; i1++) {
    float s = FS[i1].z * FS[i1].w; if (s < 0.02) continue;
    float fl = 0.75 + 0.15 * sin(t * 13.0 + FS[i1].x) + 0.1 * sin(t * 29.0 + FS[i1].y);
    float R = 55.0 * s + 6.0;
    float rr = length(float2((pb.x - FS[i1].x) / (1.6 * R), (pb.y - FS[i1].y - 0.05 * R) / (0.4 * R)));
    float4 g = rr < 0.45 ? lerp(float4(1.0, 0.745, 0.314, 0.95), float4(1.0, 0.431, 0.118, 0.6), rr / 0.45)
                         : lerp(float4(1.0, 0.431, 0.118, 0.6), float4(0.784, 0.196, 0.039, 0.0), saturate((rr - 0.45) / 0.55));
    b += g.rgb * g.a * 0.16 * fl;
  }
  // Rauchfahnen der Feuer (normal gemischt, rgba 60,62,66)
  for (int i2 = 0; i2 < 7; i2++) {
    float s = FS[i2].z * FS[i2].w; if (s < 0.02) continue;
    float up = FS[i2].y - 18.0 * s - pb.y;
    float hmax = 120.0 * s + 50.0;
    if (up > 0.0 && up < hmax) {
      float dx = pb.x - FS[i2].x - 0.4 * up - 4.0 * sin(up * 0.05 - t * 0.9 + FS[i2].x);
      float wd = (10.0 + 0.55 * up) * s + 5.0;
      float n = 0.6 + 0.25 * sin(up * 0.07 - t * 1.3 + FS[i2].x) + 0.15 * sin(dx * 0.11 + t * 0.7);
      float a = exp(-dx * dx / (wd * wd)) * (1.0 - up / hmax) * saturate(up / 12.0) * n * 0.32 * saturate(s * 1.8);
      b = lerp(b, float3(0.235, 0.243, 0.259), a);
    }
  }
  // ---- Explosionen (2 Plätze): Rauch, Feuerball, Funken ----
  for (int j1 = 0; j1 < 2; j1++) {
    float ex = j1 == 0 ? E0x : E1x, ey = j1 == 0 ? E0y : E1y, te = j1 == 0 ? tE0 : tE1, k = j1 == 0 ? E0k : E1k, sd = j1 == 0 ? E0s : E1s;
    if (te < 0.0 || te > 11.0) continue;
    // Rauch (26 Ballen im Browser, hier 14 dichtere)
    for (int i3 = 0; i3 < 14; i3++) {
      float r1 = frac(sin(i3 * 12.9898 + sd * 78.233) * 43758.5453), r2 = frac(sin(i3 * 4.1414 + sd * 3.17) * 24634.6345);
      float r3 = frac(sin(i3 * 7.77 + sd * 1.23) * 9631.17), r4 = frac(sin(i3 * 2.31 + sd * 9.71) * 7351.3);
      float tb = te - 0.4 * r4; if (tb <= 0.0) continue;
      float mx = 6.0 + 4.0 * r3; float u = tb / mx; if (u >= 1.0) continue;
      float vx = r1 * 50.0 - 25.0 + 8.0, vy = -(10.0 + 30.0 * r2);
      float2 P = float2(ex + (r2 * 60.0 - 30.0) * k + vx * (1.0 - exp(-0.3 * tb)) / 0.3, ey + (r1 * 35.0 - 20.0) * k + vy * (1.0 - exp(-0.15 * tb)) / 0.15);
      float R = (30.0 + 30.0 * r3) * k + (14.0 + 16.0 * r4) * k * tb;
      float d = length(pb - P) / R;
      float sh = saturate(1.0 - smoothstep(0.15, 1.0, d)) * (0.8 + 0.2 * sin(d * 7.0 + i3));
      b = lerp(b, float3(0.235, 0.243, 0.259), saturate(0.95 * min(1.0, tb * 3.0) * (1.0 - u) * (1.0 - u) * sh * 0.5));
    }
  }
  // Flammen der Feuerquellen (additiv, Farbe nach Höhe wie hot -> flame -> ember)
  for (int i4 = 0; i4 < 7; i4++) {
    float s = FS[i4].z * FS[i4].w; if (s < 0.02) continue;
    float fl = 0.8 + 0.12 * sin(t * 17.0 + FS[i4].x) + 0.08 * sin(t * 31.0 + FS[i4].y);
    float Hf = (40.0 + 60.0 * s) * (0.6 + 0.6 * s); float Wf = 24.0 * (0.5 + s);
    float qy = FS[i4].y + 3.0 - pb.y; float v = qy / Hf;
    if (v < -0.2 || v > 1.05) continue;
    float dx = (sin(qy * 0.09 - t * 7.3 + FS[i4].x) * 0.6 + sin(qy * 0.21 - t * 13.1 + FS[i4].y) * 0.4) * saturate(v) * 0.32 * Wf;
    float wdt = 0.5 * Wf * (1.0 - 0.78 * saturate(v)) * fl;
    float xx = (pb.x - FS[i4].x - dx) / max(wdt, 1.0);
    float dens = saturate(1.0 - xx * xx) * smoothstep(-0.2, 0.05, v) * (1.0 - smoothstep(0.5, 1.05, v));
    dens *= 0.72 + 0.28 * sin(pb.x * 0.35 + t * 15.0 + qy * 0.12);
    float vv = saturate(v);
    float3 col = vv < 0.25 ? lerp(float3(1.0, 0.98, 0.86), float3(1.0, 0.75, 0.31), vv / 0.25)
               : (vv < 0.65 ? lerp(float3(1.0, 0.75, 0.31), float3(1.0, 0.43, 0.12), (vv - 0.25) / 0.4) : lerp(float3(1.0, 0.43, 0.12), float3(0.9, 0.31, 0.08), (vv - 0.65) / 0.35));
    b += col * dens * 1.05 * (1.0 - 0.45 * vv);
  }
  // Feuerbälle: Kern + Ballen (heiß -> orange -> Ruß), Nachdetonationen, Funken
  for (int j2 = 0; j2 < 2; j2++) {
    float ex = j2 == 0 ? E0x : E1x, ey = j2 == 0 ? E0y : E1y, te = j2 == 0 ? tE0 : tE1, k = j2 == 0 ? E0k : E1k, sd = j2 == 0 ? E0s : E1s;
    if (te < 0.0 || te > 2.2) continue;
    for (int bs = 0; bs < 3; bs++) {
      float q1 = frac(sin(bs * 5.17 + sd * 3.71) * 1931.7), q2 = frac(sin(bs * 9.13 + sd * 1.93) * 7713.1), q3 = frac(sin(bs * 3.3 + sd * 8.1) * 3313.9);
      float dl = bs == 0 ? 0.0 : 0.06 + 0.24 * q1;
      float2 O = bs == 0 ? float2(ex, ey) : float2(ex + (q2 * 80.0 - 40.0) * k, ey + (q3 * 40.0 - 30.0) * k);
      float kk = bs == 0 ? k : k * (0.45 + 0.25 * q1);
      float tb = te - dl; if (tb < 0.0) continue;
      float cmax = bs == 0 ? 0.18 : 0.12;
      if (tb < cmax) {                                     // Kern (additiv)
        float u = tb / cmax; float R = (bs == 0 ? 80.0 : 45.0) * kk * (0.35 + 0.65 * min(1.0, u * 5.0));
        float rr = length(pb - O) / R;
        float4 g = rr < 0.25 ? lerp(float4(1, 1, 0.94, 1), float4(1, 0.9, 0.63, 0.9), rr / 0.25)
                 : (rr < 0.6 ? lerp(float4(1, 0.9, 0.63, 0.9), float4(1, 0.59, 0.2, 0.35), (rr - 0.25) / 0.35) : lerp(float4(1, 0.59, 0.2, 0.35), float4(1, 0.35, 0.08, 0), saturate((rr - 0.6) / 0.4)));
        b += g.rgb * g.a * pow(1.0 - u, 1.6);
      }
      int np = bs == 0 ? 30 : 11;
      for (int i5 = 0; i5 < 30; i5++) {
        if (i5 >= np) break;
        float r1 = frac(sin(i5 * 12.9898 + bs * 3.1 + sd * 78.233) * 43758.5453), r2 = frac(sin(i5 * 4.1414 + bs * 1.7 + sd * 3.17) * 24634.6345);
        float r3 = frac(sin(i5 * 7.77 + bs * 2.9 + sd * 1.23) * 9631.17), r4 = frac(sin(i5 * 2.31 + bs * 5.3 + sd * 9.71) * 7351.3);
        float mx = 0.45 + 0.65 * r3; float u = tb / mx; if (u >= 1.0) continue;
        float a = r1 * 6.2832, v = (40.0 + 190.0 * r2) * kk * sqrt(r4);
        float vx = cos(a) * v, vy = sin(a) * v * 0.7 - 50.0, e = exp(-3.2 * tb);
        float2 P = O + float2(r4 * 16.0 - 8.0, r2 * 16.0 - 8.0) + float2(vx * (1.0 - e) / 3.2, (vy + 9.375) * (1.0 - e) / 3.2 - 9.375 * tb);
        float R = (30.0 + 45.0 * r3) * kk * (0.6 + u * 0.9);
        float d = length(pb - P) / R;
        if (u < 0.18) {
          float dd = d / 0.7;
          float4 g = dd < 0.35 ? lerp(float4(1, 0.98, 0.86, 1), float4(1, 0.82, 0.43, 0.85), dd / 0.35) : lerp(float4(1, 0.82, 0.43, 0.85), float4(1, 0.55, 0.16, 0), saturate((dd - 0.35) / 0.65));
          b += g.rgb * g.a * 0.22 * (1.0 - u / 0.18);
        }
        float4 pc = u < 0.22 ? float4(1.0, 0.839, 0.471, 0.55) : (u < 0.5 ? float4(0.922, 0.431, 0.137, 0.5) : float4(0.275, 0.188, 0.149, 0.45));
        float av = (0.45 + 0.45 * r1) * (u < 0.5 ? 0.95 : 0.95 * pow((1.0 - u) / 0.5, 2.0));
        float sh = saturate(1.0 - smoothstep(0.2, 1.0, d)) * (0.75 + 0.25 * sin(d * 9.0 + i5 * 1.7 + r2 * 6.0));
        b = lerp(b, pc.rgb, saturate(av * pc.a * 1.6 * sh));
      }
    }
    // Funken (additiv, Schwerkraft)
    for (int i6 = 0; i6 < 24; i6++) {
      float r1 = frac(sin(i6 * 3.917 + sd * 5.11) * 15731.7), r2 = frac(sin(i6 * 8.11 + sd * 2.07) * 45731.3), r3 = frac(sin(i6 * 1.37 + sd * 6.6) * 28731.9);
      float mx = 0.8 + 1.2 * r3; float u = te / mx; if (u >= 1.0) continue;
      float a = -r1 * 3.14159, v = (120.0 + 300.0 * r2) * k;
      float2 P = float2(ex + cos(a) * v * (1.0 - exp(-0.6 * te)) / 0.6, ey + sin(a) * v * te + 130.0 * te * te);
      float aa = 1.0 - u; float R = (1.0 + 1.4 * r3) * (0.6 + 0.6 * aa);
      float cov = saturate(R - length(pb - P) + 0.5);
      b += float3(1.0, (160.0 + 80.0 * aa) / 255.0, 70.0 * aa / 255.0) * aa * cov;
    }
  }
  // ---- #trees (vor dem Feuer, hinter den Figuren) ----
  float4 tr = Texture2DSample(TR, TRSampler, saturate(iuv));
  b = lerp(b, tr.rgb, tr.a);
  o = lerp(saturate(b), Fg, al);                                                  // Figur (gamma-gemischt wie der Browser-Canvas) über den Ebenen
}
// ---- naher Schnee (110 Flocken, z 0.7-1.6) über allem ----
for (int L2 = 0; L2 < 4; L2++) {
  float z = 0.8 + 0.25 * L2; float cs = 251.0;
  float2 q = pf - float2(wind * z, 75.0 * z * t) + float2(L2 * 71.3, L2 * 33.9);
  float2 ci = floor(q / cs); float2 lc = frac(q / cs);
  float h1 = frac(sin(dot(ci, float2(26.651, 91.731)) + L2 * 5.0) * 43758.5453);
  float h2 = frac(sin(dot(ci, float2(63.7, 17.3)) + L2 * 11.0) * 24634.6345);
  float2 d = (lc - float2(0.1 + 0.8 * h1, 0.1 + 0.8 * h2)) * cs + float2(cos(1.3 * t + h2 * 6.28) * 14.0 * z / 1.3, 0.0);
  float rr = length(d) / (3.4 * z + 0.6);
  float pr = rr < 0.4 ? lerp(1.0, 0.7, rr / 0.4) : (rr < 1.0 ? lerp(0.7, 0.0, (rr - 0.4) / 0.6) : 0.0);
  o = lerp(o, float3(1, 1, 1), saturate(0.75 / (0.6 + z * 0.5) * pr));
}
// ---- #flash (mix-blend-mode: screen) ----
if (Fl > 0.003) {
  float d = length(fw - float2(FlX, FlY)) / FlR;
  float4 g = d < 0.35 ? lerp(float4(1.0, 0.667, 0.353, 0.55), float4(1.0, 0.47, 0.157, 0.12), d / 0.35) : lerp(float4(1.0, 0.47, 0.157, 0.12), float4(0, 0, 0, 0), saturate((d - 0.35) / 0.35));
  o = 1.0 - (1.0 - o) * (1.0 - g.rgb * g.a * Fl);
}
return o;

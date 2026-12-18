struct FS {
  // 3D-Wertrauschen: ein Zugriff auf T_Rauschen (G = R um (37,239) verschoben -> Nachbarebene in z)
  float n(Texture2D tx, SamplerState ss, float3 x) {
    float3 i = floor(x), f = x - i; f = f * f * (3.0 - 2.0 * f);
    float iz = i.z - 256.0 * floor(i.z / 256.0);
    float2 uv = i.xy + float2(37.0, 239.0) * iz + f.xy;
    float2 rg = tx.SampleLevel(ss, (uv + 0.5) / 256.0, 0).rg;
    return lerp(rg.x, rg.y, f.z);
  }
  float3 h3(float3 p) { p = frac(p * float3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return frac((p.xxy + p.yxx) * p.zyx); }
  float ign(float2 p) { return frac(52.9829189 * frac(dot(p, float2(0.06711056, 0.00583715)))); }
};
FS fs;
float3 d = WP - CP; float L = length(d); float3 r = d / max(L, 1.0);
float cdv = CD.r, sdv = max(SD.r, 1.0);
if (cdv > 1.0 && cdv < sdv) L *= cdv / sdv;               // Splat-Figur: Strahl endet an ihr (schreibt nur Custom Depth)
float weit = min(L, MaxWeit);
float jit = fs.h3(float3(Parameters.SvPosition.xy, fmod(View.StateFrameIndex, 61) * 7.3)).x;      // wie Filmkorn, kein Raster
const int N = 16;
float Tr = 1.0; float3 C = 0; float s0 = 0.0; float3 drift = Drift.xyz;
float sonne = pow(saturate(dot(r, normalize(Sonne.xyz))), 5.0);
for (int k = 1; k <= N; k++) {
  float u = k / (float)N; float s1 = weit * u * u; float ds = s1 - s0; float sm = s0 + ds * jit; s0 = s1;
  float3 p = CP + r * sm; float hz = p.z - BodenZ;
  // große Bänke: öffnen und schließen die Sicht, die Oberfläche des Smogsees wogt
  float bank = fs.n(TX, TXSampler, (p - drift * 0.55) * 0.00042 + float3(0, 0, T * 0.02));
  float see = SeeZ + (bank - 0.5) * 900.0;
  float prof = hz < see ? 1.0 : exp(-(hz - see) / Abfall);
  float boden = exp(-max(hz, 0.0) / 55.0);
  // Schwaden: verzerrtes Rauschen, zieht mit dem Wind, steigt langsam
  float3 q = (p - drift) * Skala; q.z = q.z * 1.6 - T * Brodeln * 0.12;
  float w1 = fs.n(TX, TXSampler, q * 0.9 + 11.3), w2 = fs.n(TX, TXSampler, q * 0.9 + 47.7);
  q += (float3(w1, w2, w1 * w2 * 2.0) - 0.5) * 1.9;
  float f1 = fs.n(TX, TXSampler, q * 1.7), f2 = fs.n(TX, TXSampler, q * 4.1 + 5.2), f3 = fs.n(TX, TXSampler, q * 9.3 - T * 0.07);
  // weit weg sind die Schritte länger als die Wirbel: Feines ausblenden statt flimmern lassen
  float g1 = exp(-ds * Skala * 0.55), g2 = exp(-ds * Skala * 1.5), g3 = exp(-ds * Skala * 3.4);
  f1 = lerp(0.5, f1, g1); f2 = lerp(0.5, f2, g2); f3 = lerp(0.5, f3, g3);
  float f = f1 * 0.56 + f2 * 0.29 + f3 * 0.15;
  float dicht = smoothstep(0.30, 0.74, f); dicht = lerp(dicht, dicht * dicht, 0.5) * Kontrast;
  float rho = Dichte * prof * (0.22 + dicht * lerp(0.35, 2.6, smoothstep(0.30, 0.72, bank)));
  rho += Dichte * boden * BodenSchicht * (0.3 + 1.8 * smoothstep(0.42, 0.75, fs.n(TX, TXSampler, float3(q.xy * 2.6, T * 0.11))));
  // Innenraum des Kiosks: dort nur, was durch die Tür hereinkriecht
  float3 ki = abs(p - InnenM.xyz) - InnenR.xyz; float ik = smoothstep(80.0, -60.0, max(ki.x, max(ki.y, ki.z)));
  rho *= lerp(1.0, 0.10 + 0.5 * boden, ik);
  rho *= saturate((sm - Nah) / max(Nah * 1.2, 1.0));
  // Licht: Seite zum Himmel hin heller (Dichteunterschied Richtung Sonne), unten in den Straßen fast schwarz
  float g = fs.n(TX, TXSampler, (q + normalize(Sonne.xyz) * 0.35) * 1.7); g = lerp(0.5, g, g1);
  float hell = saturate(0.46 + (f1 - g) * Kontur + (bank - 0.5) * 0.5) * lerp(HellUnten, 1.0, saturate(hz / 1900.0)) * lerp(1.0, 0.72, saturate(rho * 160.0));
  float3 col = lerp(Dunkel.rgb, Farbe.rgb, hell) + SonnenFarbe.rgb * sonne * (0.25 + 0.75 * saturate(hz / 1500.0)) * 0.5;
  float a = 1.0 - exp(-rho * ds);
  C += Tr * a * col; Tr *= 1.0 - a;
  if (Tr < 0.004) break;
}
// Streuung: Dinge verschwimmen im Rauch, bevor sie verschwinden
float2 uv0 = GetDefaultSceneTextureUV(Parameters, 14); float2 px = View.ViewSizeAndInvSize.zw * View.ViewSizeAndInvSize.y / 1080.0;
float2 mi = UV - 0.5; float rand_ = saturate(dot(mi, mi) * 2.6);
float trueb = saturate(1.0 - Tr) * saturate(L / 900.0) * Streu * exp(-max(L - 4000.0, 0.0) / 9000.0) + Enge * rand_ * 9.0;
float3 bild = Bild.rgb;
if (trueb > 0.6) {
  float3 su = bild; float wi = jit * 6.283;
  for (int b = 0; b < 8; b++) {
    float ra = trueb * sqrt((b + 0.5) / 8.0); float an = wi + b * 2.39996;
    float2 uvb = ClampSceneTextureUV(uv0 + float2(cos(an), sin(an)) * ra * px, 14);
    su += SceneTextureLookup(uvb, 14, false).rgb;
  }
  bild = su / 9.0;
}
float3 aus = bild * Tr + C;
// Lampe (Kiosk): warmer Lichthof, der durch den Rauch leuchtet, bevor man die Tür sieht
float3 zl = Lampe.xyz - CP; float bt = dot(zl, r); float hh = max(length(zl - r * bt), 95.0);
float ein = (atan((min(L, weit) - bt) / hh) + atan(bt / hh)) / hh;
float aussen = exp(-max(length(zl) - 300.0, 0.0) / LampeWeit);
aus += (1.0 - aus) * (1.0 - exp(-LampeFarbe.rgb * ein * 60.0 * aussen)) * (0.75 + 0.5 * fs.n(TX, TXSampler, float3(UV * 5.0, T * 0.4)));
// Asche: Flocken in Weltzellen, sinken und taumeln
if (Asche > 0.01) {
  for (int m = 0; m < 7; m++) {
    float ab = 55.0 + m * m * 15.0 + m * 34.0; if (ab > L) break;
    float zelle = 46.0 + m * 15.0; float3 pf = (CP + r * ab - drift * 0.5 + float3(0, 0, T * (26.0 + m * 3.0))) / zelle;
    float3 id = floor(pf); float3 z = fs.h3(id + m * 17.0);
    if (z.x > 0.34 * Asche) continue;
    float3 mitte = (fs.h3(id.zxy + 3.7) - 0.5) * 0.55 + 0.10 * sin(T * (0.8 + z.yzx * 1.7) + z * 6.28);
    float3 v = (frac(pf) - 0.5) - mitte; v -= r * dot(v, r);
    float gr = lerp(0.0035, 0.0115, z.z * z.z); float fl = length(v * float3(1.0, 1.0, 1.0 + 1.2 * sin(T * 3.0 + z.y * 40.0)));
    float al = smoothstep(gr, gr * 0.45, fl) * Tr * 0.85;
    aus = lerp(aus, lerp(float3(0.05, 0.045, 0.04), float3(0.50, 0.47, 0.42), step(0.35, z.y)), al);
  }
}
// der Blick wird eng: Ränder zu, wenig Farbe
float gl = dot(aus, float3(0.3, 0.59, 0.11));
aus = lerp(aus, gl.xxx * float3(1.0, 0.95, 0.80), 0.25 + 0.35 * Enge * rand_);
aus *= 1.0 - saturate(Enge * smoothstep(0.10, 0.62, dot(mi, mi) * 1.9));
// Rote Lichter brennen durch (Lichterwelle am Prolog-Ende): Rot 0 = aus
if (Rot > 0.01) {
  float rk = saturate((Bild.r / max(max(Bild.g, Bild.b), 0.02) - 1.5) * 2.5) * saturate(Bild.r * 5.0 - 0.4) * Rot * saturate(Tr * 1.6 + 0.12);
  aus = lerp(aus, float3(saturate(Bild.r * 1.5), Bild.g * 0.22, Bild.b * 0.16), rk);
}
return lerp(Bild.rgb, aus, Anteil);

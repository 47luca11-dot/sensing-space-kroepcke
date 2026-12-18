// Liquid Glass, Kern des Postprocess-Materials M_PP_GlasLinse2 (16.12.2026). Derselbe Text läuft im WebGL-Prototyp (Makros) und in Unreal.
// Eingänge: UV (Viewport 0..1), VS (Viewport px), SZ(uv) = Szene (Anzeigewerte), V_LICHT/V_LINSE/V_MAUS/V_RISS/V_R(i)/V_Q(i)
//   LICHT x Winkel, y Stärke, z Glitch, w Zeit | LINSE x Anzahl, y Abdunklung 0..1, z Verschmelzung px, w px je Slate-Einheit
//   MAUS xy px, z Stärke | RISS x Panel-Index, y Stärke 0..1, z Seed | R = Rechteck (UV) | Q x Radius px, y Brechung px, z Band px, w Anteil
float2 px = UV * VS;
float3 orig = SZ(UV);
float4 LI = V_LICHT; float4 LN = V_LINSE; float4 MA = V_MAUS; float4 RI = V_RISS;
int n = int(LN.x + 0.5);
if (n <= 0 && LN.y <= 0.001) return orig;
float sk = max(LN.w, 0.2);
float km = max(LN.z, 1.0);
float D = 10000.0; float Ds = 10000.0; float A = 0.0; float As = 0.0; float tiefe = 1.0; float bez = 20.0;
float2 N = float2(0.0, -1.0); float2 PN = float2(0.0, 0.0); float2 pr = float2(0.0, 0.0); float2 hr = float2(1.0, 1.0); float riss = 0.0;
// ---- Form: alle Glasflächen als ein Abstandsfeld, nahe Flächen fließen ineinander (weiches Minimum) ----
for (int i = 0; i < 8; i++) {
    if (i >= n) break;
    float4 R = V_R(i); float4 Q = V_Q(i);
    if (Q.w <= 0.001) continue;
    float2 a0 = R.xy * VS; float2 a1 = R.zw * VS;
    float2 h = (a1 - a0) * 0.5; float2 p = px - (a0 + a1) * 0.5;
    float r = min(Q.x, min(h.x, h.y));
    float ex = (r < min(h.x, h.y) * 0.9) ? 2.5 : 2.0;                       // große Panels: stetige Ecke (Superellipse), Kapseln: Kreis
    float2 q = abs(p) - (h - float2(r, r)); float2 mq = max(q, float2(0.0001, 0.0001)) / r;
    float len = pow(pow(mq.x, ex) + pow(mq.y, ex), 1.0 / ex) * r;
    float innen = min(max(q.x, q.y), 0.0);
    float d = ((innen < 0.0) ? innen : len) - r;
    float2 g = float2(pow(mq.x, ex - 1.0), pow(mq.y, ex - 1.0));
    if (innen < 0.0) g = (q.x > q.y) ? float2(1.0, 0.0) : float2(0.0, 1.0);
    g = normalize(g + float2(0.00001, 0.00001)) * float2(p.x < 0.0 ? -1.0 : 1.0, p.y < 0.0 ? -1.0 : 1.0);
    float m = saturate(0.5 + 0.5 * (D - d) / km);
    D = lerp(D, d, m) - km * m * (1.0 - m);
    N = lerp(N, g, m); A = lerp(A, Q.w, m); PN = lerp(PN, p / h, m); tiefe = lerp(tiefe, Q.y, m); bez = lerp(bez, min(Q.z, min(h.x, h.y)), m);
    if (abs(float(i) - RI.x) < 0.5) { pr = p; hr = h; riss = RI.y * Q.w; }
    float2 q2 = abs(p - float2(0.0, 12.0 * sk)) - (h - float2(r, r));        // Schatten: dieselbe Form, nach unten versetzt
    float ds = length(max(q2, float2(0.0, 0.0))) + min(max(q2.x, q2.y), 0.0) - r;
    if (ds < Ds) { Ds = ds; As = Q.w; }
}
N = normalize(N + float2(0.00001, 0.00001));
// ---- außerhalb: Abdunklung + weicher Schatten ----
float2 vg = (UV - float2(0.5, 0.5)) * float2(1.0, 0.8);
float dim = LN.y * (0.06 + 0.55 * dot(vg, vg) * 2.0);
float sch = smoothstep(46.0 * sk, -26.0 * sk, Ds); sch = sch * sch * 0.42 * As;
float3 hinten = orig * (1.0 - dim) * (1.0 - sch);
float cov = saturate(0.5 - D) * saturate(A * 1.6);
if (cov <= 0.0) return hinten;
// ---- Brechung: konvexer Rand (Superellipse), Snell mit n = 1.5 -> der Rand spiegelt das Bild nach innen ----
float x = saturate(-D / max(bez, 1.0));
float u = 1.0 - x; float u4 = min(u * u * u * u, 0.9995);
float steig = u * u * u / pow(1.0 - u4, 0.75);
float th1 = atan(steig * 1.25); float th2 = asin(sin(th1) / 1.5);
float bieg = tan(th1 - th2);
float2 off = -N * bieg * tiefe * A - PN * float2(5.0, 5.0) * sk * A;
// ---- Risse: Scherben um einen Einschlag an der Oberkante (Voronoi in log-polar), jede Scherbe bricht etwas anders ----
float rk = 0.0; float rs = 0.0;
if (riss > 0.001 && abs(pr.x) < hr.x + 1.0 && abs(pr.y) < hr.y + 1.0) {
    float2 cp = pr - float2(0.34, -0.985) * hr; float rr = length(cp) + 0.001;
    float reich = (0.28 + 0.80 * riss) * hr.x;
    if (rr < reich) {
        float2 lp = float2(log(rr / (5.0 * sk) + 1.0) * 1.55, atan2(cp.y, cp.x) / 6.2831853 * 13.0);
        float2 ce = floor(lp); float f1 = 9.0; float f2 = 9.0; float2 b1 = float2(0.0, 0.0); float2 b2 = float2(0.0, 0.0); float2 id = float2(0.0, 0.0);
        for (int yy = -1; yy <= 1; yy++) { for (int xx = -1; xx <= 1; xx++) {
            float2 c2 = ce + float2(float(xx), float(yy));
            float2 cw = float2(c2.x, c2.y - 13.0 * floor(c2.y / 13.0)) + float2(RI.z, RI.z);
            float2 hh = frac(sin(float2(dot(cw, float2(127.1, 311.7)), dot(cw, float2(269.5, 183.3)))) * 43758.5453);
            float2 v = c2 + hh * 0.9 + float2(0.05, 0.05) - lp; float dd = dot(v, v);
            if (dd < f1) { f2 = f1; b2 = b1; f1 = dd; b1 = v; id = hh; } else if (dd < f2) { f2 = dd; b2 = v; }
        } }
        float2 bb = b2 - b1; float ed = dot((b1 + b2) * 0.5, bb) / max(length(bb), 0.001);      // Abstand zur Kante in Zellen
        float skal = rr / (1.55 * (1.0 + 5.0 * sk / rr)); float pxd = ed * min(skal, rr * 0.4833);
        float weg = saturate((reich * (0.55 + 0.45 * id.x) - rr) / (reich * 0.35));
        rk = exp(-pxd * pxd / (0.55 * sk * sk)) * weg;
        rs = weg * (id.y - 0.5);
        off += (id - float2(0.5, 0.5)) * 15.0 * sk * weg;
    }
}
// ---- Glitch der Brille: Zeilen reißen ----
float zeile = frac(sin(floor(px.y / (7.0 * sk)) * 12.9898 + floor(LI.w * 14.0) * 4.137) * 43758.5453);
off.x += (zeile > 0.82 ? (zeile - 0.91) * 420.0 * sk : 0.0) * LI.z * A;
// ---- Unschärfe (Vogel-Scheibe, quadratisch gemittelt) mit Farbsaum am Rand in einem Durchgang ----
float innen2 = smoothstep(0.0, 1.0, x);
float rb = lerp(0.5, 1.4, innen2) * sk * A;
float saum = 0.20 * bieg; float bunt = saturate(bieg * 2.5);          // Farbsaum nur im Randband, sonst fleckt die Fläche
float3 su = float3(0.0, 0.0, 0.0); float3 gw = float3(0.0, 0.0, 0.0);
for (int j = 0; j < 64; j++) {
    float fj = float(j); float rad = sqrt((fj + 0.5) / 64.0); float an = fj * 2.3999632;
    float t = frac(fj * 0.61803 + 0.31) * 2.0 - 1.0;
    float2 o = off * (1.0 + saum * t) + float2(cos(an), sin(an)) * rad * rb;
    float3 s = SZ(clamp(UV + o / VS, float2(0.001, 0.001), float2(0.999, 0.999)));
    float3 gg = saturate(float3(1.0, 1.0, 1.0) - abs(float3(t, t, t) - float3(0.6, 0.0, -0.6)) * 1.1) + float3(0.02, 0.02, 0.02);
    gg = lerp(float3(1.0, 1.0, 1.0), gg, bunt);
    su += s * s * gg; gw += gg;
}
float3 c = sqrt(su / gw);
// ---- Ton: klares Glas (Luca 16.12.: viel durchsichtiger). Nur helle Stellen werden gedämpft, damit weiße Schrift lesbar bleibt ----
float lum = dot(c, float3(0.30, 0.59, 0.11));
float ziel = lum * (1.0 - 0.30 * smoothstep(0.30, 1.0, lum)) * 0.97 + 0.004;
float3 ton = c * (ziel / max(lum, 0.004));
float klar = u * u;                                                          // am Rand bleibt das Glas klar
float3 glas = lerp(ton, c * 1.04 + float3(0.02, 0.02, 0.02), klar * 0.6);
// ---- Licht: schmale Kante auf der Lichtseite + Gegenlicht, weiches Glühen innen, Schimmer, Maus ----
float2 L = float2(cos(LI.x), sin(LI.x)); float nd = dot(N, L);
float vorn = pow(saturate(nd), 2.2); float hint = pow(saturate(-nd), 2.6) * 0.62;
float ks = (D + 1.0 * sk) / (0.85 * sk);
float kante = exp(-ks * ks) * (0.09 + 0.91 * (vorn + hint));
float gl = exp(D / (5.5 * sk)) * (vorn * 0.17 + hint * 0.14);
float flaeche = saturate(0.5 - 0.5 * PN.y) * 0.012;
float2 md = (px - MA.xy) / (170.0 * sk); float maus = exp(-dot(md, md)) * MA.z;
float w = saturate((kante * 0.92 + gl) * LI.y + flaeche + maus * (0.022 + 0.35 * exp(D / (4.0 * sk))) + rk * 0.42 + rs * 0.10);
float3 lf = lerp(float3(1.0, 1.0, 1.0), saturate(c * 1.5 + float3(0.35, 0.35, 0.35)), 0.35);
glas = glas + (float3(1.0, 1.0, 1.0) - glas) * lf * w;
float unten = exp(D / (9.0 * sk)) * saturate(-nd) * 0.10; glas *= 1.0 - unten;
glas = lerp(glas, glas * float3(0.65, 1.05, 1.18) + float3(0.0, 0.03, 0.05), saturate(LI.z) * 0.6);
return lerp(hinten, glas, cov);

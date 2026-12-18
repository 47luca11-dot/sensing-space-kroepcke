// Medienfassade (Mo, 16.12.2026) – Custom-Knoten von M_Werbung_Screen (gebaut von ue_werbung_bau.py), Umsetzung von web/js/werbung.js FRAG.
// Video: obere Hälfte = VR-Ebene, untere Hälfte = Code-Ebene (pipeline/werbung_video/render.mjs).
// Die Bildkoordinaten kommen aus der Weltposition (nicht aus Mesh-UVs): flach = Ebene Mitte/AX/AY/AZ, gebogen = Zylinder um Mitte.
// Eingänge: Video (Textur), WP / CP (Welt- und Kameraposition, cm), EA (Belichtung der Augenanpassung), Zeit,
//   Mitte, AX (rechts), AY (oben), AZ (Normale, aus dem Screen heraus), Geo = (Typ 0 flach / 1 gebogen, Breite m, Höhe m), Radius (m, gebogen),
//   Bogen = (Winkel Anfang, Winkel Ende in rad), Mix (0 VR … 1 Code), Glitch, Tiefe (Schaukasten m), Dim, HellVR, HellCode, Seed,
//   KachelM (Kachelkante m), Px = Bildpunkte je Ebene (x, y), Anpassung (0 = leuchtet unabhängig von der Belichtung, 1 = wie Weltlicht), Gamma
struct WBF {
    float h12(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
    // uv: x 0..1 links->rechts, y 0..1 unten->oben; ebene 0 = VR (obere Bildhälfte), 1 = Code (untere)
    float3 lies(Texture2D T, SamplerState Ts, float2 uv, float ebene, float gam) {
        float v = clamp((1.0 - saturate(uv.y)) * 0.5, 0.0015, 0.4985) + 0.5 * ebene;
        float3 c = Texture2DSample(T, Ts, float2(saturate(uv.x), v)).rgb;
        return pow(max(c, 0.0), gam);
    }
    float3 inhalt(Texture2D T, SamplerState Ts, float2 uv, float cm, float hv, float hc, float gam) {
        float3 a = cm < 0.999 ? lies(T, Ts, uv, 0.0, gam) * hv : float3(0.0, 0.0, 0.0);
        float3 b = cm > 0.001 ? lies(T, Ts, uv, 1.0, gam) * hc : float3(0.0, 0.0, 0.0);
        return lerp(a, b, cm);
    }
    // Schaukasten: Strahl von der Kamera durch die Bildebene in einen Kasten der Tiefe dep (Meter, Screen-Raum: x rechts, y oben, z heraus)
    float3 kasten(Texture2D T, SamplerState Ts, float2 uv, float cm, float3 cam, float2 sz, float dep, float hv, float hc, float gam) {
        float3 p = float3((uv - 0.5) * sz, 0.0);
        float3 rd = normalize(p - cam);
        if (rd.z > -1e-3) return inhalt(T, Ts, uv, cm, hv, hc, gam);
        float2 hs = sz * 0.5;
        float tb = -dep / rd.z;
        float tx = abs(rd.x) > 1e-5 ? (sign(rd.x) * hs.x - p.x) / rd.x : 1e9;
        float ty = abs(rd.y) > 1e-5 ? (sign(rd.y) * hs.y - p.y) / rd.y : 1e9;
        float t = min(tb, min(tx, ty));
        float3 q = p + rd * t;
        float dz = -q.z / max(dep, 1e-3);
        if (tb <= min(tx, ty)) {
            float3 c = inhalt(T, Ts, q.xy / sz + 0.5, cm, hv, hc, gam);
            return c * (0.92 - 0.06 * length(q.xy / hs));
        }
        bool seite = tx <= ty;
        float3 n = seite ? float3(-sign(rd.x), 0.0, 0.0) : float3(0.0, -sign(rd.y), 0.0);
        float3 r = reflect(rd, n);
        float tr = r.z < -1e-3 ? (-dep - q.z) / r.z : 1e9;
        float3 q2 = q + r * tr;
        float3 refl = inhalt(T, Ts, saturate(q2.xy / sz + 0.5), cm, hv, hc, gam) * (n.y > 0.5 ? 0.42 : 0.22);
        float3 wand = lerp(float3(0.010, 0.012, 0.020), float3(0.0, 0.012, 0.016), cm);
        float kante = exp(-dz * 18.0) * (1.0 - cm) * 0.9;
        float tiefe = exp(-dz * 1.6);
        float2 g = (seite ? float2(q.z, q.y) : float2(q.x, q.z)) * 1.25;
        float raster = (1.0 - smoothstep(0.0, 0.06, min(abs(frac(g.x) - 0.5), abs(frac(g.y) - 0.5)))) * cm;
        return (wand + refl) * tiefe + float3(0.95, 0.88, 0.75) * kante * hv * 0.5 + float3(0.2, 0.7, 0.85) * raster * 0.35;
    }
};
WBF f;
float3 d = WP - Mitte;
float2 uv;
float3 camL = float3(0.0, 0.0, 10.0);
float2 groesse;
float3 N;
if (Geo.x < 0.5) {
    uv = float2(dot(d, AX) / (Geo.y * 100.0) + 0.5, dot(d, AY) / (Geo.z * 100.0) + 0.5);
    float3 c = CP - Mitte;
    camL = float3(dot(c, AX), dot(c, AY), dot(c, AZ)) / 100.0;
    groesse = Geo.yz;
    N = AZ;
} else {
    float th = atan2(d.x, d.y);                                   // wie im Browser: Punkt = Mitte + (sin th, cos th) * R
    uv = float2((th - Bogen.x) / (Bogen.y - Bogen.x), d.z / (Geo.z * 100.0));
    groesse = float2(Radius * abs(Bogen.y - Bogen.x), Geo.z);
    N = normalize(float3(d.x, d.y, 0.0) + 1e-5);
}
// --- Übergang: Kacheln brechen auf (VR -> Code), versetzt nach Zufall + Laufrichtung; Glitch der verschlissenen Brille reißt einzelne Kacheln auf
float2 tiles = max(float2(1.0, 1.0), round(groesse / max(KachelM, 0.05)));
float2 tc = uv * tiles, id = floor(tc), tl = frac(tc);
float rnd = f.h12(id + Seed * 17.0);
float ord = 0.55 * rnd + 0.45 * (id.x / max(tiles.x - 1.0, 1.0));
float m = smoothstep(ord * 0.55, ord * 0.55 + 0.45, Mix);
float gl = step(1.0 - 0.45 * Glitch, f.h12(id * 1.7 + floor(Zeit * 14.0)));
m = max(m, gl * saturate(Glitch * 1.5));
float k = sin(m * 3.14159);
float2 tl2 = (tl - 0.5) / (1.0 - 0.22 * k) + 0.5;
float codeMix = smoothstep(0.38, 0.62, m);
float3 col;
if (tl2.x < 0.0 || tl2.x > 1.0 || tl2.y < 0.0 || tl2.y > 1.0) {
    col = float3(0.0, 0.02, 0.03) + float3(0.25, 0.85, 1.0) * 0.6 * k * step(0.5, f.h12(id * 3.1 + floor(Zeit * 6.0)));
} else {
    float2 cuv = (id + tl2) / tiles;
    col = (Tiefe > 0.001 && Geo.x < 0.5) ? f.kasten(Video, VideoSampler, cuv, codeMix, camL, groesse, Tiefe, HellVR, HellCode, Gamma)
                                         : f.inhalt(Video, VideoSampler, cuv, codeMix, HellVR, HellCode, Gamma);
    float l = dot(col, float3(0.299, 0.587, 0.114));
    col = lerp(col, l * float3(0.55, 0.9, 1.1), k * 0.7);
    float e = min(min(tl2.x, 1.0 - tl2.x), min(tl2.y, 1.0 - tl2.y));
    col += float3(0.35, 0.9, 1.0) * (1.0 - smoothstep(0.0, 0.05, e)) * k * 1.4;
}
// --- LED-Raster aus der Nähe (blendet aus, sobald ein Bildpunkt kleiner als ~1,5 px ist)
float2 px = uv * Px.xy;
float fw = max(abs(ddx(px.x)) + abs(ddy(px.x)), abs(ddx(px.y)) + abs(ddy(px.y)));   // = fwidth (ddx/ddy wie in den Fassaden-Materialien)
float led = smoothstep(0.5, 0.15, fw);
float2 fq = abs(frac(px) - 0.5);
float dot_ = smoothstep(0.5, 0.32, max(fq.x, fq.y));
col *= lerp(1.0, 0.35 + 0.75 * dot_, led * 0.85);
// --- Blickwinkel: LEDs werden zur Seite hin dunkler
float3 V = normalize(CP - WP);
col *= lerp(0.55, 1.0, smoothstep(0.0, 0.7, abs(dot(V, N))));
col *= Dim;
// außerhalb der Bildfläche (Kanten des Schirmkörpers): schwarz
if (uv.x < -0.003 || uv.x > 1.003 || uv.y < -0.003 || uv.y > 1.003) col = float3(0.0, 0.0, 0.0);
// Leuchtdichte: weitgehend unabhängig von der Augenanpassung, damit die Screens bei Tag wie bei Smog lesbar bleiben
float ea = EA > 1e-9 ? EA : 1.0;                               // Lumen-/Raytracing-Durchgänge (EA = 0): nicht aufblasen. 17.12.: Schwelle war 1e-4,
                                                               // bei Tag liegt EA aber um 3e-5 -> Screens 40000x zu dunkel (schwarz)
col *= lerp(1.0 / ea, 1.0, saturate(Anpassung));
return max(col, 0.0);

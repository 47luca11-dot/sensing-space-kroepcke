# schnee_bau.py (08.12.): Schneesturm-Modus (Taste Ä) des Kröpcke-Spiels – MPC_Schnee, M_PP_Schnee, M_PP_SchneeDecke, S_Schneesturm.
# Vorbild: Whiteout-Video (three.js-Post 03.12.): kaum Sicht, waagerecht treibende Schlieren, Schneefegen am Boden, Böen-Schleier, flaches Licht,
# Schnee auf allen Oberseiten und an der Windseite von Pfosten/Fassaden.
#  - M_PP_SchneeDecke (vor der Transluzenz): Schneedecke aus GBuffer (Normale, Grundfarbe); Licht aus Szene/Grundfarbe geschätzt, Schatten bläulich.
#  - M_PP_Schnee (vor Bloom, HDR): Böen als Dichtefeld (3 Oktaven, windgestreckt, am Boden dichter), 14 Schritte Ray-March; Flocken als echte
#    3D-Gitterzellen (DDA, 3 Ebenen 0,5/1/2 m), je Flocke Bewegungsunschärfe (Strich entlang Wind), Unschärfe nah an der Kamera, verdeckt von Szene
#    und Figur (Custom Depth des unsichtbaren Körpers).
# MPC_Schnee: V0 (Anteil, Zeit, Böe, Sicht m), V1 (Wind m/s xyz, Turbulenz), V2 (Licht rgb, Flockendichte), V3 (Decke, PreExposure an, Belichtungszeit s, Böenstärke),
#             V4 (Flocken-Versatz m mod 512, Fusshöhe m), V5 (Böen-Versatz im Windrahmen mod 512, Windwinkel rad)
# Bauen: gs2_lauf2.ps1 schnee_bau.py, dann Content/Spiel/Schnee/*.uasset nach KroepckeUE kopieren (schnee_kopieren.sh).
import unreal, time, traceback
R = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\GS_Test"; LOG = R + r"\Saved\gs2_log.txt"; T0 = time.time()
WAV = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\schnee\S_Schneesturm.wav"
eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); D = "/Game/Spiel/Schnee"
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
if (cdep < SD.r - 3.0 && cdep < 1.0e5 && ST.r < 0.5) tS = min(tS, cdep * 0.01 / cosv);
float tEnd = tS;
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
  float t0 = lv == 0 ? 0.12 : (lv == 1 ? 4.0 : 10.0);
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
        float coc = 0.0055 * abs(tr - fokus) / fokus;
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
float3 col = SC.rgb;
float cov = DD.x * A.x;
if (cov < 0.001 || SD.r > 1.0e7) return col;
float3 N = normalize(WN.rgb + 1.0e-5);
float3 bc = BC.rgb;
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
float2 wd = normalize(W.xy + 1.0e-4);
float luv = saturate(dot(N.xy, -wd)) * saturate(1.0 - abs(up) * 1.3);  // Windseite (angeklebter Schnee)
float n5 = h.vn(p * 23.0 + 7.7, big);
float n6 = h.vn(float3(pr.y * 7.0, pr.x * 7.0, p.z * 1.3) + 3.3, big);    // senkrechte Schlieren
float seite = smoothstep(0.38, 0.72, luv * 0.95 + (n4 - 0.5) * 0.45 + (n5 - 0.5) * 0.35 + (n6 - 0.5) * 0.35) * 0.85;
float unten = saturate(-up);                                               // Unterseiten bleiben frei
float pot = max(top, seite) * (1.0 - unten);
float g = saturate((pot * (0.70 + 0.55 * n3) - (1.0 - cov) * 1.15) / 0.28);
float kahl = smoothstep(0.66, 0.84, n1) * top * 0.5;                     // vom Wind freigefegte Streifen
g *= 1.0 - kahl;
if (g <= 0.001) return col;
float3 lw3 = float3(0.2126, 0.7152, 0.0722);
float PE = lerp(1.0, View.PreExposure, DD.y);
float Lw = max(dot(LS.rgb, lw3) * PE, 1.0e-6);
float lb = max(dot(bc, lw3), 0.035);
float E = clamp(dot(col, lw3) / lb, 0.18 * Lw, 1.15 * Lw);
float sh = saturate(E / Lw);
float3 tint = LS.rgb / max(dot(LS.rgb, lw3), 1.0e-6);
float3 kalt = lerp(float3(0.78, 0.89, 1.14), float3(1.0, 1.0, 1.0), smoothstep(0.25, 0.9, sh));
float korn = 0.95 + 0.06 * n2 + 0.03 * n4 + 0.04 * (n1 - 0.5);
float3 schnee = tint * kalt * E * 0.86 * korn;
// Seitenschnee dünner: Untergrund scheint durch
float dicht = lerp(0.82, 1.0, top);
return lerp(col, schnee, g * dicht);
"""


def mpc(p):
    if eal.does_asset_exist(p): c = eal.load_asset(p)
    else:
        d, n = p.rsplit("/", 1); c = AT.create_asset(n, d, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    v = []
    for i, dv in enumerate(((0, 0, 0, 60), (12, 4, -1.2, 1), (4000, 4080, 4250, 0.8), (0, 1, 0.008, 0), (0, 0, 0, 0), (0, 0, 0, 0.3))):
        e = unreal.CollectionVectorParameter(); e.set_editor_property("parameter_name", "V%d" % i); e.set_editor_property("default_value", unreal.LinearColor(*dv)); v.append(e)
    c.set_editor_property("vector_parameters", v); eal.save_loaded_asset(c); return c


def material(name, code, ort, coll):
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
    material("M_PP_SchneeDecke", CODE_DECKE, vor_tr, coll)
    material("M_PP_Schnee", CODE_STURM, vor_bloom, coll)
    ton()
except Exception: log("FEHLER", traceback.format_exc())
log("ENDE"); unreal.SystemLibrary.quit_editor()

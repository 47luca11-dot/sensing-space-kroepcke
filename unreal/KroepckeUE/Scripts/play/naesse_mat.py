# Regen realistischer: nasse Flächen wie im Browser (uWet: Albedo × (1 − wet·(0,4 + 0,25·oben)), Rauigkeit → 0,08 oben),
# zusätzlich Pfützen mit Spiegelung (Rauigkeit 0,02) und Regenringen. Zwei Decals über der ganzen Spielwelt (Ordner "Spiel"):
#   SpielNaesse  : Modulate (Albedo multiplizieren) + Rauigkeit, Stärke MPC_UI.Naesse
#   SpielPfuetzen: Normalen-Ringe nur in den Pfützen, Stärke MPC_UI.Regen
# Dazu: Regen-Loop (synthetisch, Scripts/play/sound/Regen_Loop.wav) als /Game/Spiel/Sound/S_Regen.
def _naesse():
    import unreal, os
    eal = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
    EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    HIER = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Scripts\play"
    mpc = eal.load_asset("/Game/UI/Material/MPC_UI")
    ps = list(mpc.get_editor_property("scalar_parameters")); namen = [str(p.get_editor_property("parameter_name")) for p in ps]
    for n in ("Naesse", "Wolken"):
        if n not in namen:
            p = unreal.CollectionScalarParameter(); p.set_editor_property("parameter_name", n); ps.append(p)
    mpc.set_editor_property("scalar_parameters", ps); eal.save_loaded_asset(mpc)

    RAUSCHEN = r"""
float2 P = WP.xy / 340.0;
float n = 0.0, amp = 0.55;
for (int o = 0; o < 4; o++) {
  float2 i = floor(P), f = frac(P); float2 u = f * f * (3.0 - 2.0 * f);
  float a = frac(sin(dot(i, float2(127.1, 311.7))) * 43758.5453), b = frac(sin(dot(i + float2(1, 0), float2(127.1, 311.7))) * 43758.5453);
  float c = frac(sin(dot(i + float2(0, 1), float2(127.1, 311.7))) * 43758.5453), d = frac(sin(dot(i + float2(1, 1), float2(127.1, 311.7))) * 43758.5453);
  n += amp * lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y); P = P * 2.03 + 17.1; amp *= 0.5;
}
float3 nrm = normalize(cross(ddx(WP), ddy(WP)));
if (dot(nrm, CP - WP) < 0.0) nrm = -nrm;
float oben = smoothstep(0.55, 0.92, nrm.z);
float pf = smoothstep(0.60, 0.66, n) * oben * saturate((Naesse - 0.5) * 2.0);
"""
    def decal(name, code, ausgaben, blend, antwort):
        p = "/Game/Spiel/Material/" + name
        if globals().get("UI_OHNE_MAT"): return eal.load_asset(p)        # im vollen Level nie kompilieren, nur verwenden
        m = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(name, "/Game/Spiel/Material", unreal.Material, unreal.MaterialFactoryNew())
        MEL.delete_all_material_expressions(m)
        m.set_editor_property("blend_mode", blend)                # erst Blend-Modus, dann Domäne (sonst Kompilierfehler)
        m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
        try: m.set_editor_property("decal_response", antwort)
        except Exception as e: print("decal_response", e)
        q = {"WP": MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -900, -200),
             "CP": MEL.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, -900, -100),
             "T": MEL.create_material_expression(m, unreal.MaterialExpressionTime, -900, 0)}
        for i, n in enumerate(("Naesse", "Regen")):
            e = MEL.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, -900, 100 + 80 * i)
            e.set_editor_property("collection", mpc); e.set_editor_property("parameter_name", n); q[n] = e
        for k, (prop, typ, body) in enumerate(ausgaben):
            cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -350, -300 + 220 * k)
            cu.set_editor_property("output_type", typ)
            cu.set_editor_property("code", RAUSCHEN + body)
            ins = []
            for n in q:
                ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); ins.append(ci)
            cu.set_editor_property("inputs", ins)
            for n, e in q.items(): MEL.connect_material_expressions(e, "", cu, n)
            MEL.connect_material_property(cu, "", prop)
        MEL.recompile_material(m); eal.save_loaded_asset(m)
        return m
    F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    MP = unreal.MaterialProperty
    nass = decal("M_Decal_Naesse", None, [
        (MP.MP_BASE_COLOR, F3, "float k = 1.0 - (0.4 + 0.25 * oben) - 0.25 * pf; return float3(k, k, k);"),
        (MP.MP_ROUGHNESS, F1, "return lerp(lerp(0.55, 0.08, oben), 0.02, pf);"),
        (MP.MP_OPACITY, F1, "return saturate(Naesse) * (0.55 + 0.45 * oben);")],
        unreal.BlendMode.BLEND_MODULATE, unreal.MaterialDecalResponse.MDR_COLOR_ROUGHNESS)
    ringe = decal("M_Decal_Pfuetzen", None, [
        (MP.MP_NORMAL, F3, r"""
float2 g = WP.xy / 22.0; float2 nn = float2(0, 0);
for (int k = 0; k < 2; k++) {
  float2 gi = floor(g + k * 0.5), gf = frac(g + k * 0.5);
  float h = frac(sin(dot(gi, float2(12.9898, 78.233)) + k * 3.1) * 43758.5453);
  float2 c = float2(0.25 + 0.5 * frac(h * 7.13), 0.25 + 0.5 * frac(h * 3.71));
  float u = frac(T * 1.1 + h * 13.0);
  float2 dv = gf - c; float d = length(dv);
  float r = u * 0.45, w = 0.035;
  float wave = sin((d - r) / w * 3.14159) * exp(-pow((d - r) / (2.0 * w), 2.0)) * (1.0 - u) * (1.0 - u);
  nn += normalize(dv + 1e-4) * wave;
}
nn *= 0.35 * saturate(Regen);
return normalize(float3(nn, 1.0));"""),
        (MP.MP_OPACITY, F1, "return pf * saturate(Regen);")],
        unreal.BlendMode.BLEND_TRANSLUCENT, unreal.MaterialDecalResponse.MDR_NORMAL)
    if globals().get("UI_NUR_MAT"): print("Naesse: nur Material"); return      # leere Karte: keine Actors
    # Decals über die ganze Spielwelt, nach unten projiziert (±60 m um die Kröpcke-Höhe)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for t in ("SpielNaesse", "SpielPfuetzen"):
        for a in unreal.GameplayStatics.get_all_actors_with_tag(w, t): EAS.destroy_actor(a)
    for t, mat, prio in (("SpielNaesse", nass, 0), ("SpielPfuetzen", ringe, 1)):
        a = EAS.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(-4800, 11200, 0), unreal.Rotator(roll=0, pitch=-90, yaw=0))
        a.set_actor_label(t); a.tags = [t]; a.set_folder_path("Spiel")
        d = a.decal; d.set_decal_material(mat); d.set_editor_property("decal_size", unreal.Vector(6000, 110000, 110000))
        d.set_editor_property("sort_order", prio)
        a.set_actor_hidden_in_game(True)
    # Regengeräusch
    p = "/Game/Spiel/Sound/S_Regen"
    if not eal.does_asset_exist(p):
        t = unreal.AssetImportTask(); t.filename = os.path.join(HIER, "sound", "Regen_Loop.wav"); t.destination_path = "/Game/Spiel/Sound"
        t.destination_name = "S_Regen"; t.automated = True; t.replace_existing = True; t.save = True
        at.import_asset_tasks([t])
    s = eal.load_asset(p); s.set_editor_property("looping", True); eal.save_loaded_asset(s)
    print("Naesse ok", s.get_editor_property("duration"))


_naesse()

"""Platzhalter-Passanten (15.12.2026): baut im Mini-Projekt Prolog_Bau das Level /Game/Prolog/L_PrologMenge mit ANZAHL versteckten Figuren.
Aufruf: passanten/bau.sh. MESH TAUSCHEN: MESHES/BLEND unten ändern (gleiches Skelett wie der Blend Space) oder eigene SK_* in der Liste ergänzen.
Die Engine-Mannequins kommen aus einer Kopie des Plugins MoverExamples (nur Inhalt) und werden nach /Game/Prolog/Menge verschoben."""
import unreal, random
Z = "/Game/Prolog/Menge"; LV = "/Game/Prolog/L_PrologMenge"; ANZAHL = 44; Q = "/MoverExamples/Characters/Mannequins"
MESHES = [Z + "/SKM_Manny_Simple"]; BLEND = Z + "/P_BS_Luca1_Fortbewegung"      # unsere Geh-/Stehbewegung, uebertragen mit ue_gang.py (die Engine-Clips schleichen)
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary; AR = unreal.AssetRegistryHelpers.get_asset_registry()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not all(eal.does_asset_exist(p) for p in MESHES + [BLEND]):
    AR.scan_paths_synchronous(["/MoverExamples"], True); offen = [Q + "/Meshes/SKM_Manny_Simple", Q + "/Animations/Manny/BS_MM_WalkRun", Q + "/Animations/Manny/MM_Idle", Q + "/Animations/Manny/MM_Walk_Fwd"]; alle = []
    op = unreal.AssetRegistryDependencyOptions(); op.set_editor_property("include_soft_package_references", False)
    while offen:
        p = offen.pop()
        if p in alle or "/Materials/" in p: continue
        alle.append(p); offen += [str(d) for d in (AR.get_dependencies(p, op) or []) if str(d).startswith("/MoverExamples")]
    print("verschiebe", alle); R = []
    for p in alle:
        a = eal.load_asset(p)
        if a: R.append(unreal.AssetRenameData(a, Z, p.split("/")[-1]))
        else: print("FEHLT", p)
    print("umbenannt", at.rename_assets(R))
    for p in eal.list_assets(Z, recursive=True): eal.save_asset(p, False)
if True:
    if eal.does_asset_exist(Z + "/M_Passant"): M = eal.load_asset(Z + "/M_Passant"); MEL.delete_all_material_expressions(M)
    else: M = at.create_asset("M_Passant", Z, unreal.Material, unreal.MaterialFactoryNew())
    E = lambda c, x, y: MEL.create_material_expression(M, c, x, y)
    cu = E(unreal.MaterialExpressionCustom, -300, 0); cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("code", "float z=P.z, x=abs(P.x); float3 c=Hose; if(z<9) c=float3(.02,.018,.016); if(z>97) c=Hemd; if(x>44 && z<150) c=Haut; if(z>151) c=Haut; if(z>171.5 || (z>157 && P.y<-1.5)) c=Haar; if(Brille>.5 && z>162.5 && z<169 && P.y>4) c=float3(.004,.004,.005); return c;")
    ins = []
    vi = E(unreal.MaterialExpressionVertexInterpolator, -500, -200); ps = E(unreal.MaterialExpressionPreSkinnedPosition, -700, -200)      # Position gibt es nur im Vertex-Shader
    _pos = lambda: MEL.connect_material_expressions(ps, "", vi, "") and MEL.connect_material_expressions(vi, "", cu, "P")
    wo = E(unreal.MaterialExpressionCustom, -300, 500); wo.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)      # Kleidung liegt locker an: Hose und Jacke nach aussen druecken
    wo.set_editor_property("code", "float z=P.z, x=abs(P.x); float k=0; if(z>9 && z<97) k=1.6+1.6*smoothstep(70,12,z); if(z>=97 && z<149) k=2.6; if(x>44 && z<150) k=1.2; return N*k*smoothstep(8,16,z)*smoothstep(152,144,z);"); wi = []
    for n in ("P", "N"): i = unreal.CustomInput(); i.set_editor_property("input_name", n); wi.append(i)
    wo.set_editor_property("inputs", wi); MEL.connect_material_expressions(ps, "", wo, "P"); MEL.connect_material_expressions(E(unreal.MaterialExpressionVertexNormalWS, -700, 600), "", wo, "N"); MEL.connect_material_property(wo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    for n in ("P", "Hemd", "Hose", "Haut", "Haar", "Brille"): i = unreal.CustomInput(); i.set_editor_property("input_name", n); ins.append(i)
    cu.set_editor_property("inputs", ins); print("Pos", _pos())
    for k, n in enumerate(("Hemd", "Hose", "Haut", "Haar")):
        e = E(unreal.MaterialExpressionVectorParameter, -700, k * 160); e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", unreal.LinearColor(.2, .2, .2, 1)); print(n, MEL.connect_material_expressions(e, "", cu, n))
    br = E(unreal.MaterialExpressionScalarParameter, -700, 700); br.set_editor_property("parameter_name", "Brille"); MEL.connect_material_expressions(br, "", cu, "Brille")
    r = E(unreal.MaterialExpressionConstant, -300, 300); r.set_editor_property("r", .78)
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_BASE_COLOR); MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    M.set_editor_property("used_with_skeletal_mesh", True); MEL.recompile_material(M); eal.save_loaded_asset(M)
rnd = random.Random(12); HEMD = [(.55, .5, .4), (.05, .12, .25), (.5, .12, .07), (.75, .73, .68), (.08, .2, .12), (.6, .38, .06), (.1, .1, .11), (.3, .42, .55), (.42, .2, .3), (.2, .16, .12)]
HOSE = [(.02, .03, .06), (.03, .03, .03), (.25, .2, .13), (.06, .08, .12), (.35, .33, .3)]; HAUT = [(.55, .33, .23), (.62, .4, .3), (.3, .16, .09), (.12, .06, .035), (.45, .27, .17)]; HAAR = [(.015, .01, .008), (.06, .03, .015), (.25, .16, .07), (.3, .3, .3), (.12, .04, .015)]
MI = []
for i in range(20):
    p = Z + "/MI_Passant_%02d" % i; m = eal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_Passant_%02d" % i, Z, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m, M)
    for n, L in (("Hemd", HEMD), ("Hose", HOSE), ("Haut", HAUT), ("Haar", HAAR)): MEL.set_material_instance_vector_parameter_value(m, n, unreal.LinearColor(*(HEMD[i % len(HEMD)] if n == "Hemd" else rnd.choice(L)), 1))
    eal.save_loaded_asset(m); MI.append(m)
bs = eal.load_asset(BLEND)
try: print("Blend-Achsen", [(str(b.display_name), b.min, b.max) for b in bs.get_editor_property("blend_parameters")])
except Exception as e: print("Blend", e)
if eal.does_asset_exist(LV): LES.load_level(LV); [EAS.destroy_actor(a) for a in EAS.get_all_level_actors() if a.actor_has_tag("PrologPassant")]
else: LES.new_level(LV)
SK = [eal.load_asset(p) for p in MESHES]
for i in range(ANZAHL):
    a = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(i * 100, 0, -60000)); c = a.skeletal_mesh_component; s = SK[i % len(SK)]; c.set_skeletal_mesh_asset(s)
    for k in range(c.get_num_materials()): c.set_material(k, MI[i % len(MI)])
    c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    ad = c.get_editor_property("animation_data"); ad.set_editor_property("anim_to_play", bs); ad.set_editor_property("saved_looping", True); ad.set_editor_property("saved_playing", True); c.set_editor_property("animation_data", ad)
    h = rnd.uniform(.91, 1.03); b = h * rnd.uniform(.9, 1.1); a.set_actor_scale3d(unreal.Vector(b, b, h)); c.set_collision_profile_name("NoCollision"); c.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.tags = ["PrologPassant"]; a.set_actor_label("Passant_%02d" % i); a.set_actor_hidden_in_game(True)
e = SK[0].get_bounds(); print("Mesh-Hoehe", e.origin.z + e.box_extent.z); print("MENGE gespeichert", LES.save_current_level())

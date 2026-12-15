import unreal, spiel.kern as K
W = K.S["welt"]; GS = unreal.GameplayStatics
sk = {}
for a in GS.get_all_actors_of_class(W, unreal.SkeletalMeshActor):
    c = a.skeletal_mesh_component; m = c.get_skeletal_mesh_asset() if hasattr(c, "get_skeletal_mesh_asset") else None
    k = (m.get_name() if m else None, a.is_hidden_ed() if hasattr(a, 'is_hidden_ed') else None, c.is_visible())
    sk[k] = sk.get(k, 0) + 1
print("skel", sorted(sk.items(), key=lambda x: -x[1])[:12])
for d in GS.get_all_actors_of_class(W, unreal.DirectionalLight):
    l = d.light_component; print("sonne", d.get_name(), l.intensity, l.is_visible(), l.get_editor_property("cast_shadows"))
v = 0; fern = 0
for a in GS.get_all_actors_of_class(W, unreal.StaticMeshActor):
    m = a.static_mesh_component
    if m and m.static_mesh and m.static_mesh.get_name().startswith("fern"): fern += 1; v += m.is_visible()
print("fern", fern, "sichtbar", v)

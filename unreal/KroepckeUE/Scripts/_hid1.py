NAME='SM_GSQuads'; AN=True
def _h():
    import unreal, sys
    w=sys.modules["spiel.kern"].S["welt"]; n=0
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            m=c.get_skeletal_mesh_asset() if isinstance(c,unreal.SkeletalMeshComponent) else (c.static_mesh if isinstance(c,unreal.StaticMeshComponent) else None)
            if m and m.get_name()==NAME: c.set_visibility(AN); n+=1
    print("MESS versteckt",NAME,AN,n)
_h()

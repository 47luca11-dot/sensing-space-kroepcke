import unreal, spiel.kern as K
w = K.S["welt"]; ganz = 0; teil = 0; bsp = []; mats = {}
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    for c in a.get_components_by_class(unreal.MeshComponent):
        n = c.get_num_materials(); tr = 0
        for i in range(n):
            m = c.get_material(i)
            if not m: continue
            try: bm = m.get_base_material(); bl = bm.get_editor_property("blend_mode")
            except Exception: continue
            if bl in (unreal.BlendMode.BLEND_TRANSLUCENT, unreal.BlendMode.BLEND_ADDITIVE, unreal.BlendMode.BLEND_MODULATE):
                tr += 1; mats[bm.get_name()] = mats.get(bm.get_name(), 0) + 1
        if tr and tr == n: ganz += 1
        elif tr: teil += 1; bsp.append((a.get_name(), c.get_name(), n, tr)) if len(bsp) < 6 else None
print("ganz", ganz, "teil", teil, bsp)
print(sorted(mats.items(), key=lambda x: -x[1])[:15])

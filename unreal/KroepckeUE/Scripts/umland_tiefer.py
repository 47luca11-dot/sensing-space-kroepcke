# Umland-Platten unter den Browser-Boden (bis -2,5 m) legen, sonst verdecken sie die leichte Fassung
def _t():
    import unreal
    n = 0
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label().startswith("Umland_Boden"): l = a.get_actor_location(); a.set_actor_location(unreal.Vector(l.x, l.y, -900.0), False, False); n += 1
    print("Umland tiefer:", n)
_t()

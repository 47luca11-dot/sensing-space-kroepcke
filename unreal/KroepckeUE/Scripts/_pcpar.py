import unreal, spiel.scan as SC
c = SC.SC["punkte"].get_components_by_class(unreal.LidarPointCloudComponent)[0]
for k in ("color_source", "color_tint", "gain", "gamma", "contrast", "saturation", "offset", "intensity_influence"):
    try: print(k, getattr(c, k))
    except Exception as e: print(k, "x", e)

import unreal
c = unreal.LidarPointCloudComponent
print([m for m in dir(c) if not m.startswith("_") and m not in dir(unreal.PrimitiveComponent)])

import unreal
print("UMG", hasattr(unreal, "UMGToolSet"), "Lidar", hasattr(unreal, "LidarPointCloud"), [x for x in dir(unreal) if x.startswith("LidarPointCloud")][:12])

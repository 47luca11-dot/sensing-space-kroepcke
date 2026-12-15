import spiel.kern as K, unreal
K.V["m_lidar_std"] = unreal.EditorAssetLibrary.load_asset("/LidarPointCloud/Materials/M_LidarPointCloud")
K.V["m_leucht2"] = unreal.EditorAssetLibrary.load_asset("/Game/Spiel/Punkte/M_PunkteLeucht2")
print(K.V["m_lidar_std"], K.V["m_leucht2"])

import spiel.kern as K; MAT = K.V["m_lidar_std"]
import unreal, spiel.kern as K, spiel.scan as SC
a = SC.SC["punkte"]; c = a.get_components_by_class(unreal.LidarPointCloudComponent)[0]
print("mat vorher", c.custom_material, "intens", c.intensity_influence, "src", c.color_source)
c.custom_material = MAT
c.apply_rendering_parameters()
print("mat jetzt", c.custom_material)

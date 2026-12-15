# nach dem Kopieren: Registry neu einlesen, Carlos-Material laden und prüfen
import unreal
AR = unreal.AssetRegistryHelpers.get_asset_registry(); AR.scan_paths_synchronous(["/Game/Figuren/_Splat/GS2"], True)
m = unreal.load_asset("/Game/Figuren/_Splat/GS2/M_GS2_Carlos"); c = unreal.load_asset("/Game/Figuren/_Splat/GS2/MPC_GS2_Carlos")
for t in ("T_GS2_Carlos_D", "T_GS2_Carlos_O"):
    x = unreal.load_asset("/Game/Figuren/_Splat/GS2/" + t); print(t, x.blueprint_get_size_x(), x.blueprint_get_size_y())
print("MPC Vektoren", len(c.get_editor_property("vector_parameters")), "Material", m.get_name(), unreal.MaterialEditingLibrary.get_statistics(m).get_editor_property("num_vertex_shader_instructions"))

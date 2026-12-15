import unreal
g=unreal.SystemLibrary.get_console_variable_float_value
print("Puffer", g("r.Streaming.PoolSize"), "RT", g("r.Lumen.HardwareRayTracing"), "SP", g("r.ScreenPercentage"))

import bpy, addon_utils
addon_utils.enable("blender_mcp", default_set=False)
def los():
    try:
        bpy.context.scene.blendermcp_auto_start_server = True
        import blender_mcp
        blender_mcp._blendermcp_ensure_server_running()
    except Exception as e: print("MCP", e)
    return None
bpy.app.timers.register(los, first_interval=2.0)

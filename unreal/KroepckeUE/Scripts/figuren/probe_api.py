import unreal, sys
for p in [r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\ToolsetRegistry\Content\Python", r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\Toolsets\EditorToolset\Content\Python"]:
    if p not in sys.path: sys.path.append(p)
try:
    from editor_toolset.toolsets.blueprint import BlueprintTools
    print("BlueprintTools OK")
except Exception as e:
    import traceback; traceback.print_exc()
bs = unreal.BlendSpace1D
print([p for p in dir(bs) if not p.startswith('_')][:200])
print([n for n in dir(unreal) if 'BlendSpace' in n])

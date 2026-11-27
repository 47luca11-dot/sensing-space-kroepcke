import unreal, sys, os
exec(open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren\ue_bp_tools.py", encoding="utf-8").read())
print("BlueprintTools", [n for n in dir(BlueprintTools) if not n.startswith('_')][:60])
bs = unreal.BlendSpace1D
for prop in ("sample_data", "blend_parameters", "interpolation_param", "axis_to_scale_animation"):
    try:
        print(prop, "lesbar")
    except Exception as e: print(prop, e)
print([n for n in dir(unreal.BlendSpaceLibrary) if not n.startswith('_')])
print([n for n in dir(unreal.AnimationLibrary) if 'blend' in n.lower()][:20] if hasattr(unreal, 'AnimationLibrary') else 'keine AnimationLibrary')
print([n for n in dir(unreal) if n.startswith('BlendSample') or n == 'BlendParameter'])

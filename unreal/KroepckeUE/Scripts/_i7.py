import unreal
m=unreal.EditorAssetLibrary.load_asset("/Game/Kroepcke/PBR/M_KroepckePBR")
ex=None
try:
    ex=m.get_editor_property("editor_only_data").get_editor_property("expression_collection").get_editor_property("expressions")
except Exception as e: print("A",e)
if ex is None:
    try: ex=m.get_editor_property("expressions")
    except Exception as e: print("B",e)
cs=[e for e in (ex or []) if isinstance(e,unreal.MaterialExpressionCustom)]
print(len(ex or []), len(cs)); print(cs[0].get_editor_property("code")[-700:] if cs else None)

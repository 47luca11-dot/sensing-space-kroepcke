def _d():
    import unreal, sys
    K = sys.modules["spiel.kern"]; w = K.S["welt"]
    g = unreal.WidgetLayoutLibrary.get_viewport_widget_geometry(w)
    SBL = unreal.SlateBlueprintLibrary
    a = SBL.local_to_absolute(g, unreal.Vector2D(0, 0)); b = SBL.local_to_absolute(g, SBL.get_local_size(g))
    print("abs", a, b, "size", unreal.WidgetLayoutLibrary.get_viewport_size(w))
_d()

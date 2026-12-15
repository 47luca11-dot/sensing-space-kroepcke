import unreal
eal = unreal.EditorAssetLibrary
gm = eal.load_asset("/Game/Figuren/_Basis/BP_FigurenSpielmodus")
c = unreal.load_class(None, "/Game/Figuren/_Basis/BP_FigurenSpielmodus.BP_FigurenSpielmodus_C")
h = unreal.load_class(None, "/Game/Spiel/UI/BP_SpielHUD.BP_SpielHUD_C")
cdo = unreal.get_default_object(c); cdo.modify(); cdo.set_editor_property("hud_class", h)
gm.modify(); print("gespeichert", eal.save_asset("/Game/Figuren/_Basis/BP_FigurenSpielmodus", only_if_is_dirty=False))
print("HUD", unreal.get_default_object(c).get_editor_property("hud_class"))

NS=False
import unreal
eal = unreal.EditorAssetLibrary
for n in ("Carlos",):
    for t in ("T_%s_Albedo8K" % n, "T_%s_Normal8K" % n):
        tx = eal.load_asset("/Game/Figuren/%s/%s" % (n, t))
        tx.set_editor_property("never_stream", NS); eal.save_loaded_asset(tx)
        print(t, tx.blueprint_get_size_x(), "never_stream", tx.get_editor_property("never_stream"))

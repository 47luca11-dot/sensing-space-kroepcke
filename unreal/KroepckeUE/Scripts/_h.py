import unreal
h = unreal.register_slate_post_tick_callback(lambda dt: None)
print("Handle", type(h), repr(h)); unreal.unregister_slate_post_tick_callback(h)
print("st ist", type(globals().get("st")), "_t", globals().get("_t"))

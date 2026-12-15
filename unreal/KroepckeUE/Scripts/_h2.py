import gc, unreal
def _leer(dt): return None
n = 0
for f in gc.get_objects():
    if type(f).__name__ == "function" and f.__qualname__ == "_t" and f.__code__.co_filename == "<string>" and "capture_scene" in f.__code__.co_names:
        f.__code__ = _leer.__code__; n += 1
print("stillgelegte alte Aufnahme-Callbacks:", n)

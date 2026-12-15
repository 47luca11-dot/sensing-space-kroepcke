import spiel.kern as K, time
print("tl vor", time.time() - K.S.get("tl", 0), "welt", K.S.get("welt"), "handle", K._handle)

import spiel.kern as K, builtins
for k in getattr(builtins, "_sn_tasten", []): K.TEST["einmal"].add(k)
print("gedrueckt", getattr(builtins, "_sn_tasten", []))

import importlib, spiel.kern as K
for m in list(K.MODULE):
    importlib.reload(m); m.K = K
K.MODULE[:] = [importlib.import_module(m.__name__) for m in K.MODULE]
K.S.clear(); print("Module neu geladen, Sitzung startet neu")

import importlib, spiel.kern
importlib.reload(spiel.kern); spiel.kern.installieren(); print("INST", [m.__name__ for m in spiel.kern.MODULE])

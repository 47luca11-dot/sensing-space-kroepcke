import spiel.kern as K, spiel.grappler as G
print("zielen", K.S.get("zielen"), "ziel", G.GS.get("ziel"), "phase", G.GS.get("phase"), "prompt", K.S.get("prompt"), "rails", len(K.V.get("rails", [])))

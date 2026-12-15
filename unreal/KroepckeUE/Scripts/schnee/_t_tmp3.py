import builtins
builtins._glas_an = False
import unreal, spiel.kern as K, spiel.datensturm as D, builtins
v = D.DS["ppv"]; st = v.settings
an = getattr(builtins, "_glas_an", False)
neu = []
for b in st.weighted_blendables.array:
    nb = unreal.WeightedBlendable(); nb.object = b.object
    nb.weight = (1.0 if an else 0.0) if (b.object and b.object.get_name() == "M_PP_DatensturmGlas") else b.weight
    neu.append(nb)
wb = unreal.WeightedBlendables(); wb.array = neu; st.weighted_blendables = wb; v.settings = st
print("glas", an, [(b.object.get_name(), b.weight) for b in v.settings.weighted_blendables.array if b.object])

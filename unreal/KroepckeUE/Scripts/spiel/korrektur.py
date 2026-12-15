# Materialkorrekturen beim Spielstart (Karte und Assets bleiben unveraendert).
# 3.12. Wunsch Nutzer: Dach Café Kröpcke (Mövenpick) aus türkisem Patina-Kupfer statt Glas (Cafe_Kroepcke_Kupfer trug MI_GLAS_Glas_Cafe_Tonne).
import unreal
K = None
BASIS = "/Game/Kroepcke/Kachel_kroepcke/d0/kroepcke_nah_d0/Materials/MI_PBR_Cafe_Kupfer_Patina"
FARBE = {"Cafe_Kroepcke_Kupfer": (.10, .40, .34), "Cafe_Kroepcke_Kupfer_Falz_nocol": (.07, .30, .26), "Cafe_Kroepcke_Rippen_nocol": (.07, .30, .26)}


def start(S):
    mi = unreal.load_asset(BASIS); n = 0
    if not mi: K.log("Kupfermaterial fehlt"); return
    for a in unreal.GameplayStatics.get_all_actors_of_class(S["welt"], unreal.StaticMeshActor):
        c = a.static_mesh_component; m = c.get_editor_property("static_mesh") if c else None
        f = FARBE.get(m.get_name()) if m else None
        if not f: continue
        d = c.create_dynamic_material_instance(0, mi); d.set_vector_parameter_value("Tint", unreal.LinearColor(f[0], f[1], f[2], 1.0)); n += 1
    K.log("Kupferdach Café Kröpcke:", n, "Teile")

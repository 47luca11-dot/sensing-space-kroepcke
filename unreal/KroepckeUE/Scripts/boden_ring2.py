# Umlandboden (2.12.): statt festem Ring um +-256 m jetzt je 172-m-Rasterzelle ohne Kachel eine Platte (bis +-6 Zellen),
# dahinter vier grosse Streifen. Kacheln = Ordner "Kachel_<name>" in der Karte. Wiederholbar.
def _boden_ring2():
    import unreal, re
    ell = unreal.EditorLevelLibrary; eal = unreal.EditorAssetLibrary
    kach = set()
    for a in ell.get_all_level_actors():
        m = re.match(r"Kachel_k_(-?\d+)_(-?\d+)$", str(a.get_folder_path()))
        if m: kach.add((int(m.group(1)) // 172, int(m.group(2)) // 172))
        if str(a.get_folder_path()) == "Kachel_kroepcke": kach.add((0, 0))
    for a in ell.get_all_level_actors():
        if a.get_actor_label().startswith("Umland_Boden"): a.destroy_actor()
    plane = eal.load_asset("/Engine/BasicShapes/Plane"); mi = eal.load_asset("/Game/Kroepcke/PBR/MI_Umland_Asphalt")
    Z = -180.0; C = 17200.0; N = 6; I = (N + 0.5) * C; R = 2000000.0
    def stueck(name, x0, x1, y0, y1):
        a = ell.spawn_actor_from_object(plane, unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, Z))
        a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, (y1 - y0) / 100.0, 1))
        a.set_actor_label(name); a.set_folder_path("Umland"); a.static_mesh_component.set_material(0, mi)
    n = 0
    for i in range(-N, N + 1):
        for j in range(-N, N + 1):
            if (i, j) in kach: continue
            stueck("Umland_Boden_%d_%d" % (i, j), (i - 0.5) * C, (i + 0.5) * C, (j - 0.5) * C, (j + 0.5) * C); n += 1
    stueck("Umland_Boden_N", -R, R, -R, -I); stueck("Umland_Boden_S", -R, R, I, R)
    stueck("Umland_Boden_W", -R, -I, -I, I); stueck("Umland_Boden_O", I, R, -I, I)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("Umland: Kacheln", sorted(kach), "Platten", n)
_boden_ring2()

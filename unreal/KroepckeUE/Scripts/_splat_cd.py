def _cd():
    import unreal, array, time
    t0 = time.time()
    a = next(x for x in unreal.EditorLevelLibrary.get_all_level_actors() if x.get_actor_label() == "Splat_Luca1")
    c = a.get_component_by_class(unreal.InstancedStaticMeshComponent)
    d = array.array("f")
    with open(r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\bv9\splats_ue.bin", "rb") as f: d.frombytes(f.read())
    n = len(d) // 16; sv = c.set_custom_data_value
    for i in range(n):
        o = i * 16 + 12
        sv(i, 0, d[o], False); sv(i, 1, d[o+1], False); sv(i, 2, d[o+2], False); sv(i, 3, d[o+3], True)
    print("cd neu %.0fs" % (time.time() - t0))
_cd()

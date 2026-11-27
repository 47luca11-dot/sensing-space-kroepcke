NUR_BS = True
# Restliche Figuren importieren + Blendspaces (Idle/Gehen/Laufen) + Knoten-IDs für den Character-BP suchen
import unreal, json, os
S = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Scripts\figuren"
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\unreal\KroepckeUE\Import\Figuren"
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
FIG_JSON = '[["bv9","Luca1"],["bv10","Luca2"],["bv11","Mo"],["andis","Andis"]]'
if not globals().get("NUR_BS"):
    exec(open(S + r"\ue_10_import.py", encoding="utf-8").read())
ALLE = [["bv12", "Carlos"], ["bv9", "Luca1"], ["bv10", "Luca2"], ["bv11", "Mo"], ["andis", "Andis"]]
for fid, name in ALLE:
    d = "/Game/Figuren/" + name
    skm = eal.load_asset(d + "/SK_" + name)
    if skm is None: print("fehlt", name); continue
    skel = skm.get_editor_property("skeleton")
    tempo = json.load(open(os.path.join(BASE, fid, "tempo.json")))["clips"]
    vw = tempo[fid + "_Walk"]["tempo"] * 100; vr = tempo[fid + "_Run"]["tempo"] * 100
    p = d + "/BS_" + name + "_Fortbewegung"
    if eal.does_asset_exist(p): bs = eal.load_asset(p)
    else:
        f = unreal.BlendSpaceFactory1D(); f.set_editor_property("target_skeleton", skel)
        bs = at.create_asset("BS_" + name + "_Fortbewegung", d, unreal.BlendSpace1D, f)
    bp = bs.get_editor_property("blend_parameters")
    par = bp[0]
    par.set_editor_property("display_name", "Tempo"); par.set_editor_property("min", 0.0); par.set_editor_property("max", 450.0); par.set_editor_property("grid_num", 6)
    bp[0] = par
    bs.set_editor_property("blend_parameters", bp)
    def smp(clip, x, rate):
        s = unreal.BlendSample()
        s.set_editor_property("animation", eal.load_asset("%s/Clips/A_%s_%s" % (d, name, clip)))
        s.set_editor_property("sample_value", unreal.Vector(x, 0, 0))
        s.set_editor_property("rate_scale", rate)
        return s
    bs.set_editor_property("sample_data", [smp("Idle_Breathing", 0.0, 1.0), smp("Walk", 150.0, 150.0 / vw), smp("Run", 450.0, 450.0 / vr)])
    # Achse danach erneut setzen -> PostEditChange(BlendParameters) validiert + resampelt die Samples
    bp2 = bs.get_editor_property("blend_parameters"); p2 = bp2[0]
    p2.set_editor_property("grid_num", 5); bp2[0] = p2; bs.set_editor_property("blend_parameters", bp2)
    p2.set_editor_property("grid_num", 6); bp2[0] = p2; bs.set_editor_property("blend_parameters", bp2)
    try:
        print(name, "gültig:", [s.get_editor_property("is_valid") for s in bs.get_editor_property("sample_data")])
    except Exception as e:
        print(name, "is_valid?", str(e)[:80])
    try: bs.set_editor_property("target_weight_interpolation_speed_per_sec", 6.0)
    except Exception as e: print("interp", e)
    eal.save_loaded_asset(bs)
    print(name, "Blendspace", len(bs.get_editor_property("sample_data")), "Samples, Raten %.2f %.2f" % (150 / vw, 450 / vr))
for _n in ["Carlos", "Luca1", "Luca2", "Mo", "Andis"]:
    _bs = eal.load_asset("/Game/Figuren/%s/BS_%s_Fortbewegung" % (_n, _n))
    print(_n, "Samples", [s.get_editor_property("animation").get_name() if s.get_editor_property("animation") else None for s in _bs.get_editor_property("sample_data")])
    eal.save_directory("/Game/Figuren/" + _n, only_if_is_dirty=True, recursive=True)
    # Redirectors aufräumen
unreal.AssetToolsHelpers.get_asset_tools().fixup_referencers([eal.load_asset(p) for p in eal.list_assets("/Game/Figuren", recursive=True) if isinstance(eal.load_asset(p), unreal.ObjectRedirector)]) if False else None

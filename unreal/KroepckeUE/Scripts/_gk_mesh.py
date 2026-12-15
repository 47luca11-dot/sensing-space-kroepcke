NEU=[['bv9','Luca1']]; MIT_CLIPS=False; BS_SPEICHERN=False; NUR_TEST=False
# Unreal (NICHT automatisch ausführen – über ue_run.py/ue_warte_run.py, wenn der Editor frei ist):
# Figuren nach bl_finger_rig / bl_anim_natur / bl_blinzeln neu einspielen:
#   1) Skeletal Mesh SK_<Name> neu (Legacy-FBX wie ue_81_mesh) MIT Morph Targets (Blinzeln), Referenzpose des Skeletts
#      aktualisieren (Fingerknochen haben neue Ruhelage), danach Material-Slots nach Slotnamen zuweisen
#      (Slot mit "Haende" -> MI_<Name>_Haende, sonst MI_<Name>; 8K-Texturen hängen an den MIs).
#   2) Alle Clips aus SK_<Name>.fbx in einen Zwischenordner importieren und die vorhandenen A_<Name>_<Clip> per
#      consolidate_assets ersetzen (Referenzen in Blendspaces/ABPs zeigen danach auf die neuen Daten), neue Clips
#      (Idle_Atemlos) neben den alten Clips ablegen. Kurven mit nur 0 (Shape-Key-Spur Blinzeln) werden nicht importiert,
#      damit SetMorphTarget("Blinzeln") aus dem Spiel nicht von Clip-Kurven überschrieben wird.
#   3) Blendspaces der Figur einmal im Editor öffnen + speichern (wie ue_73_bsedit), sonst Ruhepose.
# Vorher im Explorer: SK_<Name>_vor_anim.fbx ist die Sicherung des alten FBX.
# Einstellungen (vor dem exec per globals setzen):
#   NEU = [["bv9","Luca1"], ...]      Figuren
#   NUR_TEST = True                   nur in den Zwischenordner importieren + Bericht, nichts ersetzen
#   MIT_MESH / MIT_CLIPS / BS_SPEICHERN = True|False
import unreal, os
NEU = globals().get("NEU", [["bv9", "Luca1"], ["bv12", "Carlos"], ["bv11", "Mo"], ["bv10", "Luca2"], ["andis", "Andis"]])
NUR_TEST = globals().get("NUR_TEST", False)
MIT_MESH = globals().get("MIT_MESH", True)
MIT_CLIPS = globals().get("MIT_CLIPS", True)
BS_SPEICHERN = globals().get("BS_SPEICHERN", True)
BASE = r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren"
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
ar = unreal.AssetRegistryHelpers.get_asset_registry()

def setze(obj, prop, wert):
    try:
        obj.set_editor_property(prop, wert); return True
    except Exception as e:
        print("  (Option %s nicht gesetzt: %s)" % (prop, str(e)[:80])); return False

def mesh_neu(fid, name):
    d = "/Game/Figuren/" + name
    skel = eal.load_asset(d + "/SK_%s_Skeleton" % name)
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("import_animations", False); ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False); ui.set_editor_property("create_physics_asset", False)
    ui.set_editor_property("skeleton", skel)
    sd = ui.get_editor_property("skeletal_mesh_import_data")
    sd.set_editor_property("import_morph_targets", True); sd.set_editor_property("convert_scene", True)
    setze(sd, "update_skeleton_reference_pose", True)
    setze(sd, "import_meshes_in_bone_hierarchy", True)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(BASE, fid, "SK_%s.fbx" % name)); t.set_editor_property("destination_path", d)
    t.set_editor_property("destination_name", "SK_" + name)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    skm = eal.load_asset(d + "/SK_" + name)
    mi = eal.load_asset(d + "/MI_" + name)
    mh = eal.load_asset(d + "/MI_%s_Haende" % name) if eal.does_asset_exist(d + "/MI_%s_Haende" % name) else mi
    neu = [unreal.SkeletalMaterial(material_interface=(mh if "Haende" in str(sm.get_editor_property("material_slot_name")) else mi),
                                   material_slot_name=sm.get_editor_property("material_slot_name")) for sm in skm.get_editor_property("materials")]
    skm.set_editor_property("materials", neu)
    eal.save_loaded_asset(skm)
    try: morphs = list(skm.get_all_morph_target_names())
    except Exception:
        morphs = [m.get_name() for m in skm.get_editor_property("morph_targets")]
    print(name, "Mesh neu:", list(t.get_editor_property("imported_object_paths")), "Slots",
          [(str(s.get_editor_property("material_slot_name")), s.get_editor_property("material_interface").get_name()) for s in neu],
          "Morph Targets", morphs)
    if "Blinzeln" not in [str(m) for m in morphs]: print("  WARNUNG: Morph Target Blinzeln fehlt")

def clip_ordner(d, name):
    """Ordner, in dem die bestehenden Clips A_<Name>_* liegen (Clips/ oder direkt)."""
    for p in eal.list_assets(d, recursive=True, include_folder=False):
        n = p.split("/")[-1].split(".")[0]
        if n == "A_%s_Walk" % name: return "/".join(p.split("/")[:-1])
    return d + "/Clips"

def clips_neu(fid, name):
    d = "/Game/Figuren/" + name
    tmp = d + "/_anim_neu"
    skel = eal.load_asset(d + "/SK_%s_Skeleton" % name)
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", False); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ui.set_editor_property("skeleton", skel)
    ad = ui.get_editor_property("anim_sequence_import_data")
    ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    ad.set_editor_property("remove_redundant_keys", False)
    setze(ad, "do_not_import_curve_with_zero", True)
    setze(ad, "import_custom_attribute", False)
    ad.set_editor_property("convert_scene", True)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(BASE, fid, "SK_%s.fbx" % name)); t.set_editor_property("destination_path", tmp)
    t.set_editor_property("automated", True); t.set_editor_property("save", True); t.set_editor_property("replace_existing", True)
    t.set_editor_property("options", ui)
    at.import_asset_tasks([t])
    neu = {}
    for p in eal.list_assets(tmp, recursive=False, include_folder=False):
        if str(eal.find_asset_data(p).asset_class_path.asset_name) != "AnimSequence": continue
        nm = p.split("/")[-1].split(".")[0]
        clip = nm.split(fid + "_", 1)[1] if (fid + "_") in nm else nm
        neu[clip] = p.split(".")[0]
    ziel = clip_ordner(d, name)
    print(name, "neue Clips", len(neu), "Zielordner", ziel, sorted(neu))
    if NUR_TEST: return
    ersetzt, angelegt = [], []
    for clip, pfad in sorted(neu.items()):
        altp = "%s/A_%s_%s" % (ziel, name, clip)
        a_neu = eal.load_asset(pfad)
        if eal.does_asset_exist(altp):
            # Referenzen (Blendspace, ABP, Montagen) auf den neuen Clip umbiegen, alten ersetzen
            ok = eal.consolidate_assets(a_neu, [eal.load_asset(altp)])
            if not ok: print("  consolidate fehlgeschlagen", clip); continue
            ersetzt.append(clip)
        else:
            angelegt.append(clip)
        if not eal.rename_asset(pfad, altp): print("  Umbenennen fehlgeschlagen", pfad, "->", altp)
    print(name, "Clips ersetzt", len(ersetzt), "neu", angelegt)
    # Weiterleitungen im Zwischenordner auflösen
    try:
        reds = [eal.load_asset(p) for p in eal.list_assets(tmp, recursive=True, include_folder=False)]
        reds = [r for r in reds if isinstance(r, unreal.ObjectRedirector)]
        for fn in ("fixup_referencers", "fix_up_referencers", "fix_up_redirectors"):
            if reds and hasattr(at, fn):
                getattr(at, fn)(reds); print("  Redirectors aufgelöst:", len(reds)); break
    except Exception as e:
        print("  Redirector-Fix:", str(e)[:100])
    eal.save_directory(d, only_if_is_dirty=False, recursive=True)

unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
try:
    for fid, name in NEU:
        if not os.path.exists(os.path.join(BASE, fid, "SK_%s.fbx" % name)): print("fehlt", fid); continue
        if MIT_MESH and not NUR_TEST: mesh_neu(fid, name)
        if MIT_CLIPS: clips_neu(fid, name)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX true")

# Blendspaces einmal öffnen + speichern (sonst Ruhepose, siehe ue_73_bsedit.py)
if BS_SPEICHERN and not NUR_TEST:
    AES = unreal.get_editor_subsystem(unreal.AssetEditorSubsystem)
    bss = [eal.load_asset("/Game/Figuren/%s/BS_%s_Fortbewegung" % (n, n)) for _, n in NEU]
    bss = [b for b in bss if b]
    st90 = {"i": 0}
    def _t90(dt):
        st90["i"] += 1
        if st90["i"] == 1:
            AES.open_editor_for_assets(bss)
        elif st90["i"] == 90:
            for b in bss:
                b.modify(); eal.save_loaded_asset(b, False)
            for b in bss: AES.close_all_editors_for_asset(b)
            unreal.unregister_slate_post_tick_callback(unreal._anim90_h)
            unreal.log("[ue_90_anim] Blendspaces gespeichert")
    unreal._anim90_h = unreal.register_slate_post_tick_callback(_t90)
print("ue_90_anim: fertig (Blendspace-Speichern läuft nach ~90 Ticks)")

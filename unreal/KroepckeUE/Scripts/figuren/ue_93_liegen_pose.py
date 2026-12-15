"""Liege-Pose als Knochenliste im Komponentenraum (für MechPose im Spiel, prolog.koerper).
Grund (10.12.2026): Im -game spielte die Pool-Figur den Clip nur unzuverlässig ab (Ruhepose, Position blieb 0) -> die Pose wird hier
aus A_Luca1_Liegen ausgelesen und im Spiel direkt in die PoseableMeshComponent der Spielfigur geschrieben.
Kommandolauf: UnrealEditor-Cmd.exe KroepckeUE.uproject -run=pythonscript -script=<diese Datei> -unattended -nullrhi
Ausgabe: Import/Figuren/<id>/clips_einzeln/A_<Name>_Liegen_pose.json = {"bilder": [[[knochen, tx, ty, tz, qx, qy, qz, qw], ...], ...]}"""
import unreal, os, json
BASE = os.path.join(unreal.SystemLibrary.get_project_directory(), "Import", "Figuren")
for fid, name in [("bv9", "Luca1")]:
    d = os.path.join(BASE, fid, "clips_einzeln")
    eltern = json.load(open(os.path.join(d, "%s_knochen_eltern.json" % name)))
    anim = unreal.load_asset("/Game/Figuren/%s/Clips/A_%s_Liegen" % (name, name))
    n_bilder = anim.get_editor_property("number_of_sampled_frames") if hasattr(anim, "number_of_sampled_frames") else None
    try: n_bilder = unreal.AnimationLibrary.get_num_frames(anim)
    except Exception: pass
    bilder = []
    for f in (0, int(n_bilder // 2) if n_bilder else 60):
        namen = [unreal.Name(b) for b, _ in eltern]
        lok = unreal.AnimationLibrary.get_bone_poses_for_frame(anim, namen, f, False)
        komp = {}
        liste = []
        for (b, p), T in zip(eltern, lok):
            K_ = T if p is None else unreal.MathLibrary.compose_transforms(T, komp[p])      # erst lokal, dann Eltern
            komp[b] = K_
            t, q = K_.translation, K_.rotation
            liste.append([b, t.x, t.y, t.z, q.x, q.y, q.z, q.w])
        bilder.append(liste)
        fl = next(x for x in liste if x[0].lower() == "foot_l")
        unreal.log("LIEGEPOSE Bild %d foot_l %s" % (f, [round(v, 1) for v in fl[1:4]]))
    json.dump({"bilder": bilder, "frames": n_bilder}, open(os.path.join(d, "A_%s_Liegen_pose.json" % name), "w"))
    unreal.log("LIEGEPOSE %s %d Knochen, %d Bilder" % (name, len(eltern), len(bilder)))

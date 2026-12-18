# 16.12.2026: Der alte Einsatz city_kiosk_kroepcke (Nov., vor dem Europa-Haus-Neubau) stand noch quer im Arkadengang: Wand + Regalboeden. Entfernt genau diesen Actor und speichert die Karte.
# Aufruf ueber ue_altkiosk_weg.sh (eigener Editor, -ExecCmds "py ue_altkiosk_weg.py"); Ergebnis in Saved/altkiosk_weg.log. Das Asset selbst bleibt liegen.
import unreal, os, traceback
Z = []
def p(*a): Z.append(" ".join(str(x) for x in a))
try:
    ell = unreal.EditorLevelLibrary; w = ell.get_editor_world()
    if not w.get_path_name().startswith("/Game/Maps/Kroepcke."): unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Maps/Kroepcke"); w = ell.get_editor_world()
    al = ell.get_all_level_actors(); p("Karte", w.get_path_name(), "Actors", len(al))
    weg = [a for a in al if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name() == "city_kiosk_kroepcke"]
    p("gefunden", [(a.get_actor_label(), a.get_name()) for a in weg])
    if not w.get_path_name().startswith("/Game/Maps/Kroepcke.") or len(weg) != 1 or len(al) < 500: p("FEHLER unerwartet - nichts gespeichert")
    else:
        ell.destroy_actor(weg[0]); n = len(ell.get_all_level_actors())
        if n != len(al) - 1: p("FEHLER Anzahl", n, "- nichts gespeichert")
        else: p("entfernt, Actors", n, "gespeichert", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
except Exception: p("FEHLER", traceback.format_exc())
open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "altkiosk_weg.log"), "w", encoding="utf-8").write("\n".join(Z) + "\n")
unreal.SystemLibrary.quit_editor()

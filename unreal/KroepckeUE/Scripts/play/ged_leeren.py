# Nur Editor, PIE aus: Rendertarget schwärzen, damit nur das gespeicherte Gedächtnis die Karte wieder aufdecken kann
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
unreal.RenderingLibrary.clear_render_target2d(w, unreal.load_asset("/Game/Spiel/UI/RT_Gedaechtnis"), unreal.LinearColor(0, 0, 0, 1)); print("Gedächtnis-Textur geleert")

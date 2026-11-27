import unreal
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if isinstance(a, unreal.PostProcessVolume):
        st = a.get_editor_property("settings")
        st.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
        st.set_editor_property("auto_exposure_bias", 0.0)
        st.set_editor_property("override_auto_exposure_min_brightness", True)
        st.set_editor_property("auto_exposure_min_brightness", 10.0)
        st.set_editor_property("override_auto_exposure_max_brightness", True)
        st.set_editor_property("auto_exposure_max_brightness", 15.0)
        a.set_editor_property("settings", st)
        print("PPV belichtung gesetzt")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print([ (a.get_actor_label(), a.get_class().get_name()) for a in unreal.EditorLevelLibrary.get_all_level_actors()][:20])

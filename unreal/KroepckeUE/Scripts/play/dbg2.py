def _d():
    import unreal, sys
    st = sys.modules["spiel.start"].ST
    print("kam0", st.get("kam0"), "rot0", st.get("rot0"))
    for i, p in enumerate(st.get("fig0", [])): print("fig", i, p, st["yaw0"][i])
    k = st.get("kam")
    if k:
        c = k.get_cine_camera_component()
        print("fl", c.current_focal_length, "fb", c.filmback.sensor_width, c.filmback.sensor_height, "fov", c.field_of_view, "constrain", c.constrain_aspect_ratio)
        print("akt", k.get_actor_location(), k.get_actor_rotation())
_d()

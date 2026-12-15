# Bühne des Startbildschirms im Level (Ordner "Startbildschirm"), Lage aus StartKamera + StartFigur0..4:
# - StartKulisse: dünner Quader 1,5 m hinter der Figurenreihe, unbeleuchtet, schreibt Custom Depth (Maske für M_PP_Kulisse)
# - Lichter wie startbildschirm/main.js (key, rim, fireLight, boomLight), nur Lichtkanal 1; die Startfiguren nur auf Kanal 1,
#   damit Kröpcke-Sonne sie nicht trifft. Alles hidden in game, start.py blendet es im Menü ein.
# - Startkamera: manuelle Belichtung (Kulisse ist unbeleuchtet, Automatik würde pumpen)
def _kulisse_szene():
    import unreal, math
    EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    tag = lambda t: unreal.GameplayStatics.get_all_actors_with_tag(w, t)
    kam = tag("StartKamera")[0]; figs = [tag("StartFigur%d" % i)[0] for i in range(4)]
    for t in ("StartKulisse", "StartLichtKey", "StartLichtFuell", "StartLichtRim", "StartLichtFeuer", "StartLichtBoom"):
        for a in tag(t): EAS.destroy_actor(a)
    kp = kam.get_actor_location(); yaw = kam.get_actor_rotation().yaw
    F = unreal.Vector(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0)     # von der Kamera weg
    R = unreal.Vector(-F.y, F.x, 0); U = unreal.Vector(0, 0, 1)                         # UE: +Y rechts bei Blick +X
    P = [a.get_actor_location() for a in figs]
    mitte = unreal.Vector(sum(p.x for p in P) / 4, sum(p.y for p in P) / 4, min(p.z for p in P))
    tiefe = max((p - kp).dot(F) for p in P)                                             # hinterste Figur
    def v(r, u, f): return R * r + U * u + F * f
    # Ebene
    ziel = mitte + F * (tiefe - (mitte - kp).dot(F) + 150.0) + U * 350.0
    eb = EAS.spawn_actor_from_class(unreal.StaticMeshActor, ziel, unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    eb.set_actor_label("StartKulisse"); eb.tags = ["StartKulisse"]; eb.set_folder_path("Startbildschirm")
    smc = eb.static_mesh_component
    smc.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"))
    smc.set_material(0, unreal.load_asset("/Game/UI/Start/M_Kulisse_Ebene"))
    eb.set_actor_scale3d(unreal.Vector(0.02, 22.0, 11.0))
    smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); smc.set_editor_property("cast_shadow", False)
    smc.set_editor_property("render_custom_depth", True); smc.set_editor_property("affect_distance_field_lighting", False)
    eb.set_actor_hidden_in_game(True)
    # Lichtkanäle
    lc = unreal.LightingChannels(); lc.set_editor_property("channel0", False); lc.set_editor_property("channel1", True)
    for a in figs:
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            c.set_editor_property("lighting_channels", lc)
    x0 = P[0] - R * 10.0                                    # Browser-Ursprung (Figur LUCA 1 steht bei x = 0,10 m)
    def licht(cls, name, ort, richtung, farbe, inten, **kw):
        rot = unreal.MathLibrary.make_rot_from_x(richtung) if richtung is not None else unreal.Rotator()
        a = EAS.spawn_actor_from_class(cls, ort, rot)
        a.set_actor_label(name); a.tags = [name]; a.set_folder_path("Startbildschirm")
        k = a.light_component
        k.set_editor_property("lighting_channels", lc)
        k.set_editor_property("light_color", unreal.Color(*farbe, 255))
        k.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        for n, x in kw.items(): k.set_editor_property(n, x)
        k.set_editor_property("intensity", inten)
        a.set_actor_hidden_in_game(True)
        return a
    pos = lambda bx, by, bz: x0 + R * (bx * 100) + U * (by * 100) + F * (-bz * 100)    # three.js (x rechts, y hoch, z zur Kamera)
    licht(unreal.DirectionalLight, "StartLichtKey", pos(-2.0, 3.4, 4.5), v(2.0, -2.4, 4.5), (0xdd, 0xe6, 0xf0), 31000.0,
          atmosphere_sun_light=False, cast_shadows=True)
    licht(unreal.DirectionalLight, "StartLichtFuell", pos(1.5, 1.6, 4.5), v(-1.5, -0.5, 4.5), (0xd8, 0xe2, 0xf0), 25000.0,   # von vorn, ohne Schatten: Gesichter lesbar wie im Browser
          atmosphere_sun_light=False, cast_shadows=False)
    licht(unreal.DirectionalLight, "StartLichtRim", pos(1.5, 3, -4), v(-1.5, -3, -4), (0xb0, 0xc0, 0xd0), 26000.0,
          atmosphere_sun_light=False, cast_shadows=False)
    licht(unreal.PointLight, "StartLichtFeuer", pos(-2.6, 0.5, -1.0), None, (0xff, 0x7a, 0x2a), 113000.0,
          attenuation_radius=700.0, intensity_units=unreal.LightUnits.CANDELAS, cast_shadows=False)
    licht(unreal.PointLight, "StartLichtBoom", pos(0.5, 3.5, -8), None, (0xff, 0x9a, 0x4a), 9.9e6,
          attenuation_radius=3000.0, intensity_units=unreal.LightUnits.CANDELAS, cast_shadows=False)
    # Startkamera: manuelle Belichtung
    cc = kam.get_cine_camera_component(); pp = cc.get_editor_property("post_process_settings")
    for n, x in (("override_auto_exposure_method", True), ("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
                 ("override_auto_exposure_apply_physical_camera_exposure", True), ("auto_exposure_apply_physical_camera_exposure", False),
                 ("override_auto_exposure_bias", True), ("auto_exposure_bias", -13.5),
                 ("override_color_saturation", True), ("color_saturation", unreal.Vector4(0.78, 0.78, 0.78, 1)),      # nur Figuren: Kulisse kommt nach dem Tonemapping
                 ("override_color_contrast", True), ("color_contrast", unreal.Vector4(0.86, 0.86, 0.86, 1))):
        pp.set_editor_property(n, x)
    cc.set_editor_property("post_process_settings", pp); cc.set_editor_property("post_process_blend_weight", 1.0)
    print("Kulisse gesetzt", ziel, "Figuren", [round((p - kp).dot(F)) for p in P])


_kulisse_szene()

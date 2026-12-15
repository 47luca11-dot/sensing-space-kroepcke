import unreal, spiel.kern as K
S = K.S; cm = unreal.GameplayStatics.get_player_camera_manager(S["welt"], 0)
print("ctrl", S["pc"].get_control_rotation(), "cam", cm.get_camera_rotation(), cm.get_camera_location(), "pawn", S["pawn"].get_actor_location())
print("frames", unreal.SystemLibrary.get_frame_count())

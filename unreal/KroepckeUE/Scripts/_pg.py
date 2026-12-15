import unreal, sys
w=sys.modules["spiel.kern"].S["welt"]; unreal.SystemLibrary.execute_console_command(w,"r.ProfileGPU.ShowUI 0"); unreal.SystemLibrary.execute_console_command(w,"ProfileGPU"); print("MESS pg")

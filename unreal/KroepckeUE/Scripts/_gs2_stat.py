import unreal, sys
S=sys.modules["spiel.kern"].S
unreal.SystemLibrary.execute_console_command(S["welt"], "stat unit")

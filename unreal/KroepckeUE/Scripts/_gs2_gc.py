import unreal
unreal.SystemLibrary.execute_console_command(None, "TRANSACTION RESET"); unreal.SystemLibrary.execute_console_command(None, "obj gc")
T=[t.get_name() for t in unreal.ObjectIterator(unreal.Texture2D) if t.get_name().startswith("T_GS2_")]; print("geladene GS2-Texturen", T)

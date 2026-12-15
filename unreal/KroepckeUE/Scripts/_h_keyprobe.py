import unreal
out = []
for n in ["Tilde", "Ö", "ö", "Oe", "Semicolon", "Apostrophe", "Section", "Caret", "Ä", "Ü", "Backslash"]:
    k = unreal.Key(); k.import_text(n)
    try: v = unreal.InputLibrary.key_is_valid(k)
    except Exception as e: v = "?" + str(e)[:40]
    try: dn = str(unreal.InputLibrary.key_get_display_name(k))
    except Exception: dn = "-"
    out.append("%s:%s:%s" % (n, v, dn))
print(" | ".join(out))

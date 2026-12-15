import unreal
n = [x for x in dir(unreal) if "Niagara" in x]
print(len(n)); print([x for x in n if any(k in x for k in ("Editor", "Library", "Graph", "Script", "Factory", "Stack"))])

import unreal
print([m for m in dir(unreal.SkeletalMesh) if any(k in m.lower() for k in ("section", "lod", "material"))])
print([m for m in dir(unreal.SkeletalMeshEditorSubsystem) if not m.startswith("_")][:60] if hasattr(unreal, "SkeletalMeshEditorSubsystem") else "kein Subsystem")

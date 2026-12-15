import unreal
sd=unreal.FbxSkeletalMeshImportData()
print([p for p in dir(sd) if 'overlap' in p.lower() or 'threshold' in p.lower() or 'normal' in p.lower() or 'color' in p.lower()])

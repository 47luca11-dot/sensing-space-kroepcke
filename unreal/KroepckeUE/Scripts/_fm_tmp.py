ARG=('Mo','Helligkeit','0.85')
# fm.py: Regler eines Figurenmaterials im laufenden Editor setzen (ohne Speichern). Aufruf über fm.sh
import unreal
M=unreal.MaterialEditingLibrary; N,K,W=ARG
if N=="cvar": unreal.SystemLibrary.execute_console_command(None, "%s %s"%(K,W)); print("cvar",K,W)
else:
    i=unreal.load_asset("/Game/Figuren/%s/MI_%s"%(N,N)); M.set_material_instance_scalar_parameter_value(i,K,float(W)); M.update_material_instance(i); print(N,K,W)

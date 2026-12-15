#!/bin/bash
cd "$(dirname "$0")"; I="$(cd ../../Import/Figuren && pwd -W)"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
until grep -q "KETTE FERTIG bv11" "$I/bv11/neuhuelle_log.txt"; do sleep 20; done
mkdir -p "$I/bv11/k8alt"; mv "$I/bv11/k8/"*.png "$I/bv11/k8alt/" 2>/dev/null; mv "$I/bv11/k8/"c_*.npy "$I/bv11/k8alt/" 2>/dev/null
"$B" -b "$I/bv11/bv11_c.blend" --python bl_c8_backen.py -- "$I/bv11/k8" 8192 2>&1 | grep -E "FERTIG|rror"
./k8_kette.sh bv11 > "$I/bv11/k8/log.txt" 2>&1
./k8_nach.sh bv11
cd ..
{ echo 'NEU_MESH=[["bv11","Mo"]]'; cat figuren/ue_81_mesh.py; } > _m_tmp_mo.py; uv run --no-project --python 3.11 python ue_run.py _m_tmp_mo.py 2>&1 | grep -v "^OK" | tail -2
{ echo 'FID="bv11"; NAME="Mo"; SUF="c"'; cat _l2.py; } > _motmp.py; uv run --no-project --python 3.11 python ue_run.py _motmp.py 2>&1 | grep -v "^OK"
cat > _mon.py <<'PY'
import unreal, os
eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
tt = unreal.AssetImportTask(); tt.set_editor_property("filename", r"C:\Users\luca\Documents\Sensing Space\Claude Code\output\hannover\unreal\KroepckeUE\Import\Figuren\bv11\k8\bv11_normal.png")
tt.set_editor_property("destination_path", "/Game/Figuren/Mo"); tt.set_editor_property("destination_name", "T_Mo_Normal8K_c")
tt.set_editor_property("automated", True); tt.set_editor_property("save", False); tt.set_editor_property("replace_existing", True); at.import_asset_tasks([tt])
t = eal.load_asset("/Game/Figuren/Mo/T_Mo_Normal8K_c")
t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property("srgb", False); t.set_editor_property("flip_green_channel", True)
t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER); t.set_editor_property("never_stream", False); eal.save_loaded_asset(t)
mi = eal.load_asset("/Game/Figuren/Mo/MI_Mo"); MEL.set_material_instance_texture_parameter_value(mi, "Normal", t); eal.save_loaded_asset(mi); print("Mo Normal neu")
PY
uv run --no-project --python 3.11 python ue_run.py _mon.py 2>&1 | grep -v "^OK"
sleep 60; cd ..; ANSICHTEN="vorn hinten seite oben" ./Scripts/fig_shots.sh nach3 Mo 2>&1 | grep -c "^ok"
echo MO_FERTIG $(date +%H:%M)

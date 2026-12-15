#!/bin/bash
# speicher_ok.sh [ram_gb=6] [commit_gb=16]: Exit 0 nur, wenn JETZT genug frei ist (direkt gemessen, nicht aus dem Monitor). Vor jedem Blender-/Mini-Editor-Start: bash speicher_ok.sh || exit 1
powershell -NoProfile -Command "\$o=Get-CimInstance Win32_OperatingSystem; \$r=\$o.FreePhysicalMemory/1MB; \$c=\$o.FreeVirtualMemory/1MB; 'RAM {0:N1} Commit {1:N1}' -f \$r,\$c; if(\$r -gt ${1:-6} -and \$c -gt ${2:-16}){exit 0}else{exit 1}"

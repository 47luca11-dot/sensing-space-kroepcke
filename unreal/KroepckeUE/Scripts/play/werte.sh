#!/bin/bash
# werte.sh: "<Editor privat GB> <Commit frei GB>" (ganze Zahlen; Editor = KroepckeUE-Prozess mit dem größten Speicher)
powershell -NoProfile -c '$p=(Get-Process UnrealEditor -EA 0 | sort PrivateMemorySize64 | select -Last 1).PrivateMemorySize64; "{0} {1}" -f [int]($p/1GB), [int][math]::Floor((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)' | tr -d '\r'

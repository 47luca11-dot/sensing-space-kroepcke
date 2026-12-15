#!/bin/bash
cd "$(dirname "$0")"; { echo "ARG=('$1','$2','$3')"; cat fm.py; } > _fm_tmp.py; timeout 100 uv run --no-project --python 3.11 python ue_run.py _fm_tmp.py | grep -E "cvar|Err|$2"

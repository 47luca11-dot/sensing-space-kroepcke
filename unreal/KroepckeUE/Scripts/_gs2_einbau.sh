#!/bin/bash
# _gs2_einbau.sh liste|setzen : nur unter Editor-Sperre „figuren“
cd "$(dirname "$0")"; bash _lock.sh wer editor | grep -q "^figuren" || { echo "keine Sperre"; exit 1; }
[ "$1" = setzen ] && S=True || S=False
{ echo "SETZEN=$S"; cat _gs2_einbau.py; } > _gs2_einbau_tmp.py
timeout 300 uv run --no-project --python 3.11 python ue_run.py _gs2_einbau_tmp.py 2>&1 | grep -v Deprec

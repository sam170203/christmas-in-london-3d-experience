#!/bin/sh
# Renders everything and writes public/audio. About 40 minutes on two cores; any step can be run on its own.
set -e
: "${AUDIO_WORK:?set AUDIO_WORK to the directory made by setup.sh}"
cd "$(dirname "$0")"
PY="$AUDIO_WORK/venv/bin/python"
$PY instruments.py                    # bakes the celesta notes
for p in jazz peaceful orchestral wish street; do $PY music/$p.py; done
$PY oneshots.py
$PY vehicles.py
$PY voices.py
$PY walla.py
$PY ambience.py                       # uses some of the results above
$PY encode.py
$PY qc.py

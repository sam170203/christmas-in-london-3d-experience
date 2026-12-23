#!/bin/bash
# tools/test/shots.sh name=x,y,z,yaw,pitch,fov ... ; two at a time
D=${OUT:-/tmp/shots}; mkdir -p $D
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'n="${1%%=*}"; s="${1#*=}"; timeout 175 node tools/test/shot.cjs '"$D"'/$n.png $s ${SIZE:-960x540} ${Q:-high} ${DPR:-1} "$EXTRA" 2>&1 | grep -v "Clock\|ReadPixels" | cut -c1-900 | sed "s/^/$n: /"' _ {}

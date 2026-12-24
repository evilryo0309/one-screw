#!/bin/sh
# sh shot.sh <phone|desktop> <out.png> [scale] [samples]
# Print the sheets first: node art/draw.mjs
cd "$(dirname "$0")" && blender --background --factory-startup --python-exit-code 1 --python shoot.py -- "$@" 2>&1 | grep -E "Error|Traceback|File \"|SHOT|line [0-9]"

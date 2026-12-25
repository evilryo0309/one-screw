#!/bin/sh
# sh shot.sh <phone|desktop> <out.png> [scale] [samples] [moment.json]
# BLENDER points to the program when it is not on the path.
cd "$(dirname "$0")" && "${BLENDER:-blender}" --background --factory-startup --python-exit-code 1 --python shoot.py -- "$@" 2>&1 | grep -E "Error|Traceback|File \"|SHOT|line [0-9]|error"

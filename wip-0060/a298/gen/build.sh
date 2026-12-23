#!/bin/sh
# build.sh <compiler> <store> <batch> <name>
set -e
"$1" edit "$2" "$3" "$4.xax" || { "$1" edit "$2" "$4.xax" "$4.rej"; cat "$4.rej"; exit 1; }
"$1" resolve "$4.xax" "$4.snap"
"$1" build "$4.snap" "$4.exe" "$4.prov"

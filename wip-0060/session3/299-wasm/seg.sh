# usage: sh seg.sh <module> <n> [node flags]
m=$1; n=$2; shift 2; seg=0; i=0
while [ $i -lt $n ]; do node --no-warnings "$@" run.js "$m" < a.in >/dev/null 2>&1; [ $? = 139 ] && seg=$((seg+1)); i=$((i+1)); done 2>/dev/null
echo "$m $* segv=$seg/$n"

#!/bin/sh
# c12.sh <driver.xax> <outdir>: C1 = seed's build, C2 = C1's build; reports fixed point and times
set -e
S=/tmp/claude-0/s/814335570761/scratchpad; exec 9>$S/build.lock 8>$S/build.lock2; flock -n 9 || flock 8  # at most two compiler builds at a time
B=/home/user/wt/checked-arithmetic/compiler/bootstrap; SEED=/home/user/XAX/compiler/bootstrap/seed/xaxc-linux-x86_64
mkdir -p $2; t0=$(date +%s)
XAXC=$SEED sh $B/evolution/request-tool/request.sh $1 $B/evolution/request-tool/x86_64-linux-elf-exec-v1.target $2/req.xax </dev/null
$SEED resolve $2/req.xax $2/snap1.xax </dev/null
$SEED build $2/snap1.xax $2/c1 $2/p1 </dev/null; chmod +x $2/c1; echo "C1 $(( $(date +%s)-t0 ))s $(stat -c %s $2/c1)"
$2/c1 resolve $2/req.xax $2/snap2.xax </dev/null; $2/c1 build $2/snap2.xax $2/c2 $2/p2 </dev/null
cmp $2/c1 $2/c2 && cmp $2/snap1.xax $2/snap2.xax && echo "FIXED-POINT $(( $(date +%s)-t0 ))s"

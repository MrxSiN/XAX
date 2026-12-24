#!/bin/sh
# rv.sh <store> <outdir>: views of every function (scratch)
set -e
S=/tmp/claude-0/s/814335570761/scratchpad
mkdir -p $2/v; : > $2/empty.sel
/home/user/XAX/compiler/bootstrap/seed/xaxc-linux-x86_64 edit $1 $2/empty.sel $2/list.txt

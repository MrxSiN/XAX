#!/bin/sh
# measure.sh <before> <after> <old bootstrap dir copy> <snapshot> <out> : XAX_BENCHMARKS 15.48
a=$1; b=$2; d=$3; snap=$4; o=$5; mkdir -p $o; : > $o/samples.txt
"$a" edit $d/drv.xax $d/empty $o/list; printf 'F0\n' > $o/sel; "$a" edit $d/drv.xax $o/sel $o/f0
{ head -1 $o/f0; echo F0; echo "define @r"; tail -n +3 $o/f0; echo end; echo "replace F0 @r"; } > $o/batch
for r in 1 2 3 4 5; do for arm in $( [ $((r%2)) = 1 ] && echo "before after" || echo "after before"); do
  [ $arm = before ] && x=$a || x=$b
  t() { n=$1; shift; /usr/bin/time -f "%e %U %M %x" -o $o/t "$@" >/dev/null 2>&1; echo "$r $arm $n $(tail -1 $o/t)" >> $o/samples.txt; }
  t edit $x edit $d/drv.xax $o/batch $o/$arm.edit
  t verify $x verify $d/drv.xax $o/$arm.verify
  t resolve $x resolve $d/req.xax $o/$arm.resolve
  t build $x build $snap $o/$arm.build $o/$arm.prov
done; for k in edit verify resolve build prov; do cmp $o/before.$k $o/after.$k || echo "$r DIFF $k" >> $o/samples.txt; done; done; echo done >> $o/samples.txt

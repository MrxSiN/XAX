S=/tmp/claude-0/s/814335570761/scratchpad; cd $S/k-web; C=$S/rev-wasm/c13/c1
W=/home/user/wt/browser-workload/compiler/bootstrap/evolution/native/0060/wasm-jsonmin.xax
python3 gen.py > web-jsonmin.batch || exit 9
rm -f cand.xax; $C edit $W web-jsonmin.batch cand.xax; rc=$?; echo edit $rc
if [ $rc != 0 ]; then $C edit $W cand.xax rej.txt; cat rej.txt; exit 1; fi
$C verify cand.xax ver.rec; rc=$?; echo verify $rc
if [ $rc != 0 ]; then $C edit cand.xax ver.rec rej.txt; cat rej.txt; exit 1; fi
rm -f page.html; $C build cand.xax page.html page.prov; rc=$?; echo build $rc
if [ $rc != 0 ]; then $C edit cand.xax page.html rej.txt; cat rej.txt; exit 1; fi
ls -l cand.xax page.html; sha256sum cand.xax page.html

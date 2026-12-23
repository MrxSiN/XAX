set -e
cd /tmp/claude-0/s/057629755247/scratchpad/a354
seed=/home/user/wt/closure-record/compiler/bootstrap/seed/xaxc-linux-x86_64; S=/home/user/wt/closure-record/compiler/bootstrap/evolution/request-tool/xax_request.xax
python3 -I mkmain.py; python3 -I build.py $(head -1 rq.list | cut -d' ' -f2)
$seed edit $S closure.batch xc.xax || { $seed edit $S rej.in rej.txt 2>/dev/null; $seed edit empty xc.xax rej.txt 2>/dev/null; cat xc.xax; exit 1; }
if ! $seed verify xc.xax v.out; then cd /home/user/wt/closure-record/compiler; PYTHONPATH=src:reference:. python3 /tmp/claude-0/s/057629755247/scratchpad/a354/rv.py /tmp/claude-0/s/057629755247/scratchpad/a354/xc.xax; exit 1; fi
$seed resolve xc.xax xs.xax && $seed build xs.xax xc xc.prov && chmod 755 xc && ls -l xc xc.xax

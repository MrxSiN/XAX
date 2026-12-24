import sys
sys.path[:0]=['/home/user/wt/browser-workload/compiler/reference','/home/user/wt/browser-workload/compiler/src','/home/user/wt/browser-workload/compiler']
import xax_compiler as x
from pathlib import Path
r=x.StoreReader(Path(sys.argv[1]).read_bytes())
fn=[n for n in dir(x) if n.startswith('verify')]
try:
    x.verify_store(r)
    print('ok')
except x.XaxError as e:
    d=e.diagnostic; print(d.code,d.rule,d.expected,d.actual,d.entity[:12])
except AttributeError: print(fn)

import sys, random, os
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
sys.path.insert(0, "/home/user/wt/wasm-workload/compiler/tests")
from h import *
from wasm_corpus import _start
rng = random.Random(int(sys.argv[2])); built = {}; 
for trial in range(120):
    kind = ("page", "wasi")[trial % 2]
    try: reader, entry, target = _start(rng, "two_returns", kind)
    except Exception: continue
    snapshot(reader, entry, target, "mv/tr.xax")
    st, out = native(sys.argv[1], "mv/tr.xax")
    if st == 0:
        r = subprocess.run(["node", "-e", 'let b=require("fs").readFileSync("mv/tr.xax.wasm");const m=b.toString().match(/atob\\("([^"]*)/);if(m)b=Buffer.from(m[1],"base64");console.log(WebAssembly.validate(b))'], capture_output=True, text=True)
        key = (0, r.stdout.strip())
    else:
        key = (st, getattr(out, "rule", "decline"))
    built[key] = built.get(key, 0) + 1
print(built)


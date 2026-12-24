# scratch: every wasm32-import declaration with more than one machine result, in committed stores and platform packages
import sys, subprocess, glob, dataclasses
W = "/home/user/wt/wasm-workload"
sys.path[:0] = [W + "/compiler/src", W + "/compiler/reference"]; sys.dont_write_bytecode = True
import xax_compiler as X
def machine(cids, resolve):
    out = []
    for c in cids:
        t = resolve(c)
        if not X._is_proof_type(t):
            out.append(t)
    return out
def look(label, obj, resolve, seen):
    try:
        d = X.decode_foreign_function(obj)
    except Exception:
        return
    if d.abi != b"wasm32-import":
        return
    try:
        n = len(machine(d.outputs, resolve))
    except KeyError:
        n = "unresolved (%d outputs)" % len(d.outputs)
    seen.append((label, d.library.decode(), d.name.decode(), n))
seen = []
files = subprocess.run(["git", "-C", W, "ls-files", "*.xax"], capture_output=True, text=True).stdout.split()
failed = []
for f in files:
    data = open(W + "/" + f, "rb").read()
    if b"wasm32-import" not in data:
        continue
    try:
        r = X.StoreReader(data)
        objs = {o.cid: o for o in r.objects()}
    except Exception as e:
        failed.append((f, type(e).__name__)); continue
    for o in objs.values():
        if o.kind == X.Kind.TARGET:
            look(f, o, objs.__getitem__, seen)
from xax_platform import wasi_preview1_api
from xax_web import web_api
for name, api in (("wasi_preview1_api", wasi_preview1_api()), ("web_api", web_api())):
    values = [getattr(api, f.name) for f in dataclasses.fields(api)]
    flat = []
    for v in values:
        flat += list(v) if isinstance(v, (tuple, list)) else [v]
    table = {o.cid: o for o in flat if hasattr(o, "cid")}
    for o in flat:
        if hasattr(o, "kind") and o.kind == X.Kind.TARGET:
            look(name, o, table.__getitem__, seen)
for row in seen: print(*row)
print("declarations", len(seen), "with more than one machine result:", sum(1 for r in seen if not isinstance(r[3], int) or r[3] > 1), "unreadable stores:", failed)

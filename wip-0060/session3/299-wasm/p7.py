import sys; sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm"); from h import *
from benchmarks import jsonmin as J
pr = J.build_jsonmin("x86_64")
snapshot(pr.reader, pr.entry, pr.target, "t/jx.xax")
st, out = native(sys.argv[1], "t/jx.xax"); print(st, out if st else len(out))
print([ (o.kind.name, o.cid.hex()[:8], o.body[:2].hex()) for o in pr.reader.objects() if o.kind == X.Kind.FUNCTION and len(o.references)==1])

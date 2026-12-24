import sys
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from mv import *
leaf = Proc((("x", B64),)); leaf.ret(leaf.bin(O.ADD_WRAP, leaf["x"], 1, B64)); g = leaf.function((B64,))
p = Proc((("a", B64),)); r, = p.op(O.CALL_DIRECT, (p["a"],), (B64,), entity=g); p.ret(r); main = p.function((B64,))
objects = {o.cid: o for o in (*leaf.graph.objects.values(), g, *p.graph.objects.values(), B64)}
_, (st, out) = build(sys.argv[1], main, list(objects.values()), plain_target(()), "mv/p11.xax")
print(st, out if st else len(out))

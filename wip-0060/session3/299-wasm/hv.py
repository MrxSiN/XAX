import sys
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from h import *
import jm
from jm import ALLOC, HEAP, BYTES, MEM, B32, B64
O = X.Operation; B8 = X.bits_type(8)
from xax_structured import Proc

def prog(offset, extent=16):
    view = X.heap_view_type(extent)
    g = GraphBuilder(); b = g.block(MEM)
    raw, owner, eff = b.op(O.CALL_FOREIGN, (b.const(B32, extent), b.params[0]), (BYTES, HEAP, MEM), entity=ALLOC)
    p, v, m = b.op(O.HEAP_VIEW, (raw, owner, eff), (BYTES, view, MEM), attributes=(extent, 1))
    q = b.op1(O.ADDRESS_OFFSET, (p,), BYTES, attributes=(offset,)) if offset else p
    n = g.block(BYTES, view, MEM, BYTES)
    b.br(n, q, v, m, p)
    value, mm = n.op(O.CHECKED_LOAD_BITS_LE, (n.params[0], n.const(B32, 12), n.params[2]), (B8, MEM), attributes=(1, 1))
    mm = n.op1(O.CALL_FOREIGN, (n.params[3], n.params[1], mm), MEM, entity=jm.free(extent))
    n.ret(value, mm)
    f = g.function((MEM,), (B8, MEM))
    objs = (*g.objects.values(), MEM, B32, B8, view, HEAP, BYTES, ALLOC, jm.free(extent))
    return f, objs

for offset in (0, 4):
    f, objs = prog(offset)
    try:
        program_store(f, wasi_target(), objs)
        print(offset, "accepted")
    except X.XaxError as e:
        print(offset, e.diagnostic.rule, e.diagnostic.expected, e.diagnostic.actual)

import sys, subprocess
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from mv import *
g, o3 = group()
f = X.group_member_function(g, 0)
# entry: run the group from outside, fold its three results, exit with the remainder
p = Proc((("proc", EFF),))
a, b, c = p.op(O.CALL_DIRECT, (p.const(100, B32), p.const(9, B64)), (B64, B32, B64), entity=f)
h = p.bin(O.ADD_WRAP, p.bin(O.MUL_WRAP, a, 31, B64), p.op1(O.INT_ZERO_EXTEND, (b,), B64), B64)
h = p.bin(O.ADD_WRAP, p.bin(O.MUL_WRAP, h, 31, B64), c, B64)
status = p.op1(O.INT_TRUNCATE, (p.bin(O.UREM, h, p.const(251, B64), B64),), B32)
p["proc"] = p.op1(O.CALL_FOREIGN, (status, p["proc"]), EFF, entity=API.proc_exit)
p.ret(p["proc"])
entry = p.function((EFF,))
target = X.wasm32_general_target(X.WASM32_WASI_IDENTITY, (O.CALL_FOREIGN, O.UREM, O.INT_TRUNCATE, O.INT_ZERO_EXTEND))
objects = {o.cid: o for o in (*o3, f, *p.graph.objects.values(), *API.types, API.proc_exit, B32, B64)}
reader = program_store(entry, target, tuple(objects.values()))
snapshot(reader, entry, target, "t/wasm-multivalue.xax")
def model(n, acc, m=0):
    if n == 0: return acc, 7, (acc * 3) % (1 << 64)
    a, b, c = model(n - 1, (acc + n) % (1 << 64), 1 - m)
    return (c + 1 + (1 - m)) % (1 << 64), (b + 1) % (1 << 32), a
a, b, c = model(100, 9)
print("model exit", (((a * 31 + b) * 31 + c) % (1 << 64)) % 251)

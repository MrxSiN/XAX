import sys; sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm"); from h import *
O = X.Operation
api = wasi_preview1_api(); b32 = api.b32
import h; EXTRA2 = tuple(o for o in EXTRA if o not in (O.HEAP_VIEW, O.ROTATE_RIGHT))
B8, B64 = X.bits_type(8), X.bits_type(64)
def prog(target):
    g = GraphBuilder(); b = g.block(api.process_effect)
    a = b.const(B64, 0x123456789abcdef1); c = b.const(B64, 7)
    q = b.op1(O.UDIV, (a, c), B64); r = b.op1(O.UREM, (a, c), B64)
    x = b.op1(O.BIT_XOR, (q, r), B64); rot = x
    t = b.op1(O.INT_TRUNCATE, (rot,), B8); z = b.op1(O.INT_ZERO_EXTEND, (t,), b32)
    z = b.op1(O.BIT_AND, (z, b.const(b32, 127)), b32)
    p = b.op1(O.CALL_FOREIGN, (z, b.params[0]), api.process_effect, entity=api.proc_exit)
    b.ret(p)
    e = g.function((api.process_effect,), (api.process_effect,))
    return program_store(e, target, tuple(g.objects.values())), e
r, e = prog(wasi_target(EXTRA2))
snapshot(r, e, wasi_target(EXTRA2), "t/p2.xax")
c1 = S + "/rev-dll/c11/c1"
st, out = native(c1, "t/p2.xax"); print(st, out if st else len(out))
if st == 0: print(run_wasi("t/p2.xax.wasm"), "expect", (((0x123456789abcdef1//7) ^ (0x123456789abcdef1 % 7)) & 255) & 127)

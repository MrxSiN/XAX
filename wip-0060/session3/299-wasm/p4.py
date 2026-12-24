import sys; sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm"); from h import *
O = X.Operation; B64 = X.bits_type(64)
for name, t in (("wasi", X.wasm32_wasi_target()), ("plain-no63", plain_target(()))):
    g = GraphBuilder(); b = g.block(B64)
    b.ret(b.op1(O.ROTATE_RIGHT, b.params, B64, attributes=(5,)))
    e = g.function((B64,), (B64,))
    r = program_store(e, t, tuple(g.objects.values()))
    snapshot(r, e, t, f"t/p4_{name}.xax")
    for c in (S + "/rev-dll/c11/c1", S + "/k-wasm/b1/c1"):
        print(name, native(c, f"t/p4_{name}.xax"))

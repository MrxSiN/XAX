import sys; sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm"); from h import *
O = X.Operation
t = plain_target(())
B8, B32, B64 = X.bits_type(8), X.bits_type(32), X.bits_type(64)
def prog(width, op):
    g = GraphBuilder(); b = g.block(X.bits_type(width), X.bits_type(width))
    b.ret(b.op1(op, b.params, X.bits_type(width)))
    e = g.function((X.bits_type(width),)*2, (X.bits_type(width),))
    return program_store(e, t, tuple(g.objects.values())), e
for w, op in ((64, O.BIT_XOR), (128, O.BIT_XOR), (65, O.ADD_WRAP)):
    r, e = prog(w, op)
    path = f"t/p3_{w}.xax"
    snapshot(r, e, plain_target((O.BIT_XOR,)), path)
    st, out = native(S + "/rev-dll/c11/c1", path); print(w, op.name, st, out if st else len(out))
    if st == 0:
        print(subprocess.run(["node", "-e", 'const m=new WebAssembly.Module(require("fs").readFileSync(process.argv[1]));console.log(WebAssembly.Module.exports(m),WebAssembly.Module.imports(m))', path + ".wasm"], capture_output=True).stdout.decode())

import sys
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from mv import *
from xax_wasm import compile_wasm
def show(name, main, objects, target):
    reader = program_store(main, target, tuple({o.cid: o for o in objects}.values()))
    snapshot(reader, main, target, "mv/neg.xax")
    st, out = native(sys.argv[1], "mv/neg.xax")
    native_txt = (out.rule, out.entity[:8], out.expected, out.actual) if st == 1 else (len(out) if st == 0 else "decline")
    try:
        ref = compile_wasm(reader, main.cid, target.cid)
        ref_bytes = getattr(ref, "module", None) or getattr(ref, "code", None)
        ref_txt = (len(ref_bytes), st == 0 and ref_bytes == out)
    except Exception as e:
        ref_txt = (e.diagnostic.rule, e.diagnostic.entity[:8])
    print(name, "| native", st, native_txt, "| reference", ref_txt)
    return out if st == 0 else None

def many(n, m):
    """leaf with n parameters and m results; entry adds everything"""
    leaf = Proc(tuple(("p%d" % i, B64 if i % 3 else B32) for i in range(n)))
    vals = [leaf["p%d" % (k % n)] for k in range(m)]
    leaf.ret(*vals)
    types = [B64 if (k % n) % 3 else B32 for k in range(m)]
    g = leaf.function(tuple(types))
    p = Proc((("a", B64),))
    args = tuple(p.const(i + 1, B64 if i % 3 else B32) if i else p.op1(O.INT_TRUNCATE, (p["a"],), B32) for i in range(n))
    r = p.op(O.CALL_DIRECT, args, tuple(types), entity=g)
    acc = p["a"]
    for v, t in zip(r, types):
        acc = p.bin(O.ADD_WRAP, p.bin(O.MUL_WRAP, acc, 31, B64), v if t == B64 else p.op1(O.INT_ZERO_EXTEND, (v,), B64), B64)
    p.ret(acc)
    main = p.function((B64,))
    return main, [*leaf.graph.objects.values(), g, *p.graph.objects.values(), B32, B64]

target = plain_target((O.BIT_XOR, O.INT_TRUNCATE, O.INT_ZERO_EXTEND))
for n, m in ((1, 2), (4, 4), (10, 10), (20, 20), (28, 2), (2, 29), (30, 30), (40, 40), (1, 100), (100, 3)):
    main, objects = many(n, m)
    out = show("many %d->%d" % (n, m), main, objects, target)
    if out:
        open("mv/neg.wasm", "wb").write(out)
        a = 0x123456789abcdef
        want = a
        def pv(i):
            v = (a & 0xffffffff) if i == 0 else i + 1
            return v
        for k in range(m):
            want = (want * 31 + pv(k % n)) % (1 << 64)
        r = subprocess.run(["node", "-e", 'const b=require("fs").readFileSync("mv/neg.wasm");if(!WebAssembly.validate(b)){console.log("INVALID")}else{const f=new WebAssembly.Instance(new WebAssembly.Module(b),{}).exports.entry;console.log(BigInt.asUintN(64,f(%dn)).toString())}' % a], capture_output=True, text=True)
        print("   node", r.stdout.strip(), r.stderr[-200:], "ok" if r.stdout.strip() == str(want) else "WRONG want %d" % want)

# entry with two results
p = Proc((("a", B64),)); p.ret(p["a"], p["a"]); main = p.function((B64, B64))
show("entry 2 results", main, [*p.graph.objects.values(), B64], target)
# entry with two results, one a proof: still one machine result
EFF = wasi_preview1_api().process_effect
p = Proc((("a", B64), ("e", EFF))); p.ret(p["a"], p["e"]); main = p.function((B64, EFF))
show("entry value+effect", main, [*p.graph.objects.values(), *wasi_preview1_api().types, B64], target)
# aggregate among several results
TUP = X.tuple_type((B64, B64))
leaf = Proc((("a", B64),)); t = leaf.op1(O.AGGREGATE_MAKE, (leaf["a"], leaf["a"]), TUP); leaf.ret(t, leaf["a"]); g = leaf.function((TUP, B64))
p = Proc((("a", B64),)); t, b = p.op(O.CALL_DIRECT, (p["a"],), (TUP, B64), entity=g); p.ret(b); main = p.function((B64,))
show("aggregate + value", main, [*leaf.graph.objects.values(), g, *p.graph.objects.values(), B64, TUP], plain_target(()))

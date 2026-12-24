# scratch: multiple machine results across internal wasm calls, against the native oracle. usage: mv.py <compiler> <workdir> <seed>
import sys, itertools, json, random, subprocess
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from h import *
from xax_structured import Proc
O = X.Operation
B1, B8, B32, B64 = X.bits_type(1), X.bits_type(8), X.bits_type(32), X.bits_type(64)
EQ = X.IntCompare.EQ
OPS = (O.BIT_XOR, O.INT_TRUNCATE, O.INT_ZERO_EXTEND)

RUN = '''
const fs=require("fs");const bytes=fs.readFileSync(process.argv[1]);
if(!WebAssembly.validate(bytes)){console.log("INVALID");process.exit(99)}
const f=new WebAssembly.Instance(new WebAssembly.Module(bytes),{}).exports.entry;
const out=JSON.parse(fs.readFileSync(0)).map(([s,a,b])=>{try{return BigInt.asUintN(64,f(s,BigInt(a),BigInt(b))).toString()}catch(e){return "trap"}});
console.log(JSON.stringify(out));
'''

def leaf_pair():
    p = Proc((("a", B64), ("b", B64)))
    p.ret(p.bin(O.ADD_WRAP, p["a"], p["b"], B64), p.bin(O.MUL_WRAP, p["a"], p["b"], B64))
    return p.function((B64, B64)), list(p.graph.objects.values())

def leaf_mix():
    p = Proc((("x", B32), ("y", B64)))
    wide = p.op1(O.INT_ZERO_EXTEND, (p["x"],), B64)
    low = p.op1(O.INT_TRUNCATE, (p["y"],), B8)
    p.ret(p.bin(O.BIT_XOR, p["y"], wide, B64), p.bin(O.ADD_WRAP, p["x"], 1), low, p["y"], p.const(5, B32))
    return p.function((B64, B32, B8, B64, B32)), list(p.graph.objects.values())

def group():
    """Two mutually recursive members (n, acc) -> (b64, b32, b64); returns (group, index of the first, objects)."""
    res = (B64, B32, B64)
    def member(other):
        p = Proc((("n", B32), ("acc", B64)))
        def base(q):
            q.ret(q["acc"], q.const(7, B32), q.bin(O.MUL_WRAP, q["acc"], 3, B64))
        p.if_(p.cmp(EQ, p["n"], 0), base)
        acc = p.bin(O.ADD_WRAP, p["acc"], p.op1(O.INT_ZERO_EXTEND, (p["n"],), B64), B64)
        a, b, c = p.group_call(other, (p.bin(O.SUB_WRAP, p["n"], 1), acc), res)
        p.ret(p.bin(O.ADD_WRAP, c, 1 + other, B64), p.bin(O.ADD_WRAP, b, 1), a)
        return X.RecursionMember(p.fragment(), (B32, B64), res), list(p.graph.objects.values())
    for order in ((0, 1), (1, 0)):
        built = [member(order[1]), member(order[0])] if order == (0, 1) else [member(0), member(1)]
        members = [m for m, _ in built]
        objects = {o.cid: o for m, extra in built for o in (*extra, m.graph)}
        objects.update((o.cid, o) for o in (B32, B64))
        if X.canonical_recursion_order(members, objects.__getitem__) == (0, 1):
            g = X.recursion_group(members)
            return g, [*objects.values(), g]
    raise SystemExit("no canonical order")

API = wasi_preview1_api()
EFF = API.process_effect

def leaf_swap():
    """(effect, v) -> (v * 3, effect, v + 1): a proof result between two machine results."""
    p = Proc((("m", EFF), ("v", B32)))
    p.ret(p.bin(O.MUL_WRAP, p["v"], 3), p["m"], p.bin(O.ADD_WRAP, p["v"], 1))
    return p.function((B32, EFF, B32)), list(p.graph.objects.values())

def program(with_group=True):
    swap, o4 = leaf_swap()
    pair, o1 = leaf_pair()
    mix, o2 = leaf_mix()
    g, o3 = group()
    f = X.group_member_function(g, 0)
    p = Proc((("sel", B32), ("a", B64), ("b", B64), ("proc", EFF)))
    def case(i, body):
        p.if_(p.cmp(EQ, p["sel"], i), body)
    def fold(q, values):
        r = q.const(0, B64)
        for v, width in values:
            if width != 64:
                v = q.op1(O.INT_ZERO_EXTEND, (v,), B64)
            r = q.bin(O.ADD_WRAP, q.bin(O.MUL_WRAP, r, 1000003, B64), v, B64)
        return r
    def c0(q):
        s, m = q.op(O.CALL_DIRECT, (q["a"], q["b"]), (B64, B64), entity=pair)
        q.ret(fold(q, ((s, 64), (m, 64))), q["proc"])
    def c1(q):
        x = q.op1(O.INT_TRUNCATE, (q["a"],), B32)
        r = q.op(O.CALL_DIRECT, (x, q["b"]), (B64, B32, B8, B64, B32), entity=mix)
        q.ret(fold(q, zip(r, (64, 32, 8, 64, 32))), q["proc"])
    def c2(q):  # later results used, earlier ones not
        x = q.op1(O.INT_TRUNCATE, (q["a"],), B32)
        r = q.op(O.CALL_DIRECT, (x, q["b"]), (B64, B32, B8, B64, B32), entity=mix)
        q.ret(r[3], q["proc"])
    def c3(q):  # unused call results
        q.op(O.CALL_DIRECT, (q["a"], q["b"]), (B64, B64), entity=pair)
        q.ret(q["a"], q["proc"])
    def c4(q):  # results carried round a loop and crossed
        q.let("i", B32, q.const(0))
        def body(r):
            s, m = r.op(O.CALL_DIRECT, (r["a"], r["b"]), (B64, B64), entity=pair)
            r["a"], r["b"] = m, s
            r["i"] = r.bin(O.ADD_WRAP, r["i"], 1)
        q.while_(lambda r: r.cmp(X.IntCompare.ULT, r["i"], 9), body)
        q.ret(fold(q, ((q["a"], 64), (q["b"], 64))), q["proc"])
    def c5(q):  # recursion through the group, entered from outside
        n = q.op1(O.INT_ZERO_EXTEND, (q.op1(O.INT_TRUNCATE, (q["a"],), B8),), B32)
        r = q.op(O.CALL_DIRECT, (n, q["b"]), (B64, B32, B64), entity=f)
        q.ret(fold(q, zip(r, (64, 32, 64))), q["proc"])
    def c6(q):
        low, q["proc"], up = q.op(O.CALL_DIRECT, (q["proc"], q.op1(O.INT_TRUNCATE, (q["a"],), B32)), (B32, EFF, B32), entity=swap)
        hi, q["proc"], up2 = q.op(O.CALL_DIRECT, (q["proc"], up), (B32, EFF, B32), entity=swap)
        q.ret(fold(q, ((low, 32), (up, 32), (hi, 32), (up2, 32))), q["proc"])
    bodies = (c0, c1, c2, c3, c4, c6) + ((c5,) if with_group else ())
    for i, body in enumerate(bodies):
        case(i, body)
    p.ret(p.const(0, B64), p["proc"])
    main = p.function((B64, EFF))
    extra = (*o3, f) if with_group else ()
    objects = {o.cid: o for o in (*o1, *o2, *o4, *API.types, *extra, pair, mix, swap, *p.graph.objects.values(), B8, B32, B64)}
    return main, list(objects.values()), len(bodies)

def build(compiler, main, objects, target, path):
    reader = program_store(main, target, tuple(objects))
    snapshot(reader, main, target, path)
    return reader, native(compiler, path)

def run(compiler, work, seed, with_group=True):
    rng = random.Random(seed)
    main, objects, n = program(with_group)
    target = plain_target(OPS)
    reader, (st, out) = build(compiler, main, objects, target, work + "/mv.xax")
    if st:
        sys.exit("build %d %s" % (st, out))
    store = work + "/mvs.xax"
    open(store, "wb").write(reader.data)
    interesting = [0, 1, 2, 3, 255, 256, (1 << 32) - 1, 1 << 32, (1 << 63), (1 << 64) - 1]
    calls = [(i, a, b) for i in range(n) for a, b in
             [(rng.choice(interesting), rng.choice(interesting)) for _ in range(12)] + [(rng.getrandbits(64), rng.getrandbits(64)) for _ in range(20)]]
    r = subprocess.run(["node", "-e", RUN, work + "/mv.xax.wasm"], input=json.dumps([[i, str(a), str(b)] for i, a, b in calls]),
                       capture_output=True, text=True, timeout=600)
    if r.returncode or not r.stdout:
        sys.exit("node: " + r.stderr[-1500:])
    got = json.loads(r.stdout)
    bad = 0
    for (i, a, b), g in zip(calls, got):
        o = subprocess.run(["/tmp/claude-0/s/814335570761/scratchpad/k-wasm/diff/oracle", "run", store, main.cid.hex(), str(i), str(a), str(b)],
                           capture_output=True, text=True, timeout=600)
        want = o.stdout.split()[0] if o.returncode == 0 else ("trap" if o.returncode == 1 else "oracle%d %s" % (o.returncode, o.stderr[:100]))
        if want != g:
            bad += 1
            if bad < 8:
                print("MISMATCH case", i, a, b, "wasm", g, "oracle", want, o.stdout[:100])
    print("calls", len(calls), "mismatches", bad)

if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], int(sys.argv[3]), len(sys.argv) < 5)

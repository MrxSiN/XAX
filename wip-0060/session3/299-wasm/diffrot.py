# scratch differential: the native wasm lowering of rotate/xor/and/or/udiv/urem/truncate/zero-extend against the
# native oracle, run under Node. usage: python3 -I diff.py <compiler> <workdir> <seed> <widths...>
import sys; sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
import json, random, subprocess
from h import *
from xax_structured import Proc
O = X.Operation
B32, B64 = X.bits_type(32), X.bits_type(64)
OPS = (O.ROTATE_RIGHT, O.BIT_XOR, O.BIT_AND, O.BIT_OR, O.UDIV, O.UREM, O.INT_TRUNCATE, O.INT_ZERO_EXTEND)

def cases_for(widths, rng):
    out = []
    for w in widths:
        ks = sorted({0, 1 % w, w - 1, w // 2, rng.randrange(w), rng.randrange(w)})
        out += [(w, "rot", k) for k in ks]
        out += [(w, op, 0) for op in ("xor", "and", "or", "udiv", "urem")]
        if w > 1:
            out.append((w, "trunc", rng.randrange(1, w)))
        out.append((w, "zext", rng.randrange(w + 1, 65) if w < 64 else 0))
    return [c for c in out if not (c[1] == "zext" and c[0] == 64)]

def program(cases, target):
    proc = Proc((("sel", B32), ("a", B64), ("b", B64)))
    def narrow(p, v, w):
        return p[v] if w == 64 else p.op1(O.INT_TRUNCATE, (p[v],), X.bits_type(w))
    for i, (w, kind, k) in enumerate(cases):
        def body(p, w=w, kind=kind, k=k):
            T = X.bits_type(w)
            a = narrow(p, "a", w)
            if kind == "rot":
                r, rw = p.op1(O.ROTATE_RIGHT, (a,), T, attributes=(k,)), w
            elif kind in ("xor", "and", "or", "udiv", "urem"):
                op = {"xor": O.BIT_XOR, "and": O.BIT_AND, "or": O.BIT_OR, "udiv": O.UDIV, "urem": O.UREM}[kind]
                r, rw = p.op1(op, (a, narrow(p, "b", w)), T), w
            elif kind == "trunc":
                r, rw = p.op1(O.INT_TRUNCATE, (a,), X.bits_type(k)), k
            else:
                r, rw = p.op1(O.INT_ZERO_EXTEND, (a,), X.bits_type(k)), k
            p.ret(r if rw == 64 else p.op1(O.INT_ZERO_EXTEND, (r,), B64))
        proc.if_(proc.cmp(X.IntCompare.EQ, proc["sel"], i), body)
    proc.ret(proc.const(0, B64))
    fn = proc.function((B64,))
    return fn, tuple(proc.graph.objects.values())

def values(w, rng):
    m = (1 << w) - 1
    top = 1 << (w - 1)
    hi = lambda x: x | (rng.getrandbits(64) & ~m & ((1 << 64) - 1))  # set bits above the width too
    pairs = [(0, 1), (m, m), (m, 1), (1, m), (top, 3 & m), (rng.getrandbits(w), 0), (m, 0)]
    pairs += [(rng.getrandbits(w), rng.getrandbits(w) or 1) for _ in range(5)]
    pairs += [(rng.getrandbits(w), rng.getrandbits(max(1, w // 3)) or 1) for _ in range(2)]
    return [(hi(a), hi(b)) for a, b in pairs]

RUN = '''
const fs=require("fs");const bytes=fs.readFileSync(process.argv[1]);
if(!WebAssembly.validate(bytes)){console.log("INVALID");process.exit(99)}
const f=new WebAssembly.Instance(new WebAssembly.Module(bytes),{}).exports.entry;
const out=JSON.parse(fs.readFileSync(0)).map(([s,a,b])=>{try{return BigInt.asUintN(64,f(s,BigInt(a),BigInt(b))).toString()}catch(e){return "trap"}});
console.log(JSON.stringify(out));
'''

def main():
    compiler, work, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    widths = [int(x) for x in sys.argv[4:]]
    rng = random.Random(seed)
    cases = cases_for(widths, rng)
    target = plain_target(OPS)
    fn, objects = program(cases, target)
    reader = program_store(fn, target, objects)
    tag = "%d_%d" % (widths[0], seed)
    path = "%s/m%s.xax" % (work, tag)
    snapshot(reader, fn, target, path)
    st, out = native(compiler, path)
    if st:
        sys.exit("build %d %s" % (st, out))
    store = "%s/s%s.xax" % (work, tag)
    open(store, "wb").write(reader.data)
    calls = [(i, a, b) for i, (w, kind, k) in enumerate(cases) for a, b in values(w, rng)]
    r = subprocess.run(["node", "-e", RUN, path + ".wasm"], input=json.dumps([[i, str(a), str(b)] for i, a, b in calls]),
                       capture_output=True, text=True, timeout=600)
    got = json.loads(r.stdout)
    bad, traps = [], 0
    for (i, a, b), g in zip(calls, got):
        o = subprocess.run([S + "/k-wasm/diff/oracle", "run", store, fn.cid.hex(), str(i), str(a), str(b)],
                           capture_output=True, text=True, timeout=600)
        want = o.stdout.split()[0] if o.returncode == 0 else ("trap" if o.returncode == 1 else "exit%d:%s" % (o.returncode, o.stdout.strip()))
        traps += want == "trap"
        if want != g:
            bad.append((cases[i], a, b, "wasm", g, "oracle", want))
    print("widths %s..%s cases %d calls %d traps %d module %d bytes mismatches %d" % (widths[0], widths[-1], len(cases), len(calls), traps, len(out), len(bad)))
    for row in bad[:10]:
        print(row)

def rot_cases(widths, rng):
    return [(w, "rot", k) for w in widths for k in range(w)]
if "XROT" in __import__("os").environ: cases_for = rot_cases
main()

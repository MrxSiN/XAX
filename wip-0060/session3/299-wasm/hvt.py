import sys; sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from h import *
import jm, benchmarks.jsonmin as J
from jm import ALLOC, HEAP, BYTES, B32, B64, PROCESS, ABI, EXIT, free
from xax_structured import Proc, B1, B8
O = X.Operation; MEM = J.MEM
E = 16
VIEW = X.heap_view_type(E)
TEST = b"xax-test"
OFFSET = X.foreign_function_symbol(TEST, b"offset", (MEM,), (B32, MEM), abi=ABI)
MODE = X.foreign_function_symbol(TEST, b"mode", (MEM,), (B32, MEM), abi=ABI)

def helpers():
    # peek(off, p, view, m) -> (byte, p, view, m): extent comes from the parameter triple
    g = GraphBuilder(); b = g.block(B32, BYTES, VIEW, MEM)
    off, p, v, m = b.params
    x, m = b.op(O.CHECKED_LOAD_BITS_LE, (p, off, m), (B8, MEM), attributes=(1, 1))
    b.ret(x, p, v, m)
    peek = g.function((B32, BYTES, VIEW, MEM), (B8, BYTES, VIEW, MEM))
    gp = (*g.objects.values(), B32, B8, BYTES, VIEW, MEM)
    # same(p, view, m) -> (p, view, m): a borrowed view given back (call-result extent)
    g2 = GraphBuilder(); b = g2.block(BYTES, VIEW, MEM)
    b.ret(*b.params)
    same = g2.function((BYTES, VIEW, MEM), (BYTES, VIEW, MEM))
    return peek, same, (*gp, peek, *g2.objects.values(), same)

def main(parts="0123f"):
    peek, same, hobj = helpers()
    proc = Proc((("proc", PROCESS), ("m1", MEM), ("m2", MEM)))
    off, m2 = proc.op(O.CALL_FOREIGN, (proc.drop("m2"),), (B32, MEM), entity=OFFSET)
    mode, m2 = proc.op(O.CALL_FOREIGN, (m2,), (B32, MEM), entity=MODE)
    proc.let("off", B32, off); proc.let("mode", B32, mode); proc.let("m2", MEM, m2)
    raw, owner, effect = proc.op(O.CALL_FOREIGN, (proc.const(E, B32), proc.drop("m1")), (BYTES, HEAP, MEM), entity=ALLOC)
    p, v, m = proc.op(O.HEAP_VIEW, (raw, owner, effect), (BYTES, VIEW, MEM), attributes=(E, 1))
    proc.let("p", BYTES, p); proc.let("v", VIEW, v); proc.let("m", MEM, m)
    proc.let("i", B32, proc.const(0)); proc.let("r", B32, proc.const(0))
    def fill(q):
        byte = q.op1(O.INT_TRUNCATE, (q.bin(O.ADD_WRAP, q.bin(O.MUL_WRAP, q["i"], 7), 3),), B8)
        q["m"] = q.op1(O.CHECKED_STORE_BITS_LE, (q["p"], q["i"], byte, q["m"]), MEM, attributes=(1, 1))
        q["i"] = q.bin(O.ADD_WRAP, q["i"], 1)
    if "f" in parts: proc.while_(lambda q: q.cmp(J.NE, q["i"], E), fill)
    def direct(q):   # function-parameter extent, through a call
        if "0" not in parts: return
        x, pp, vv, mm = q.op(O.CALL_DIRECT, (q["off"], q["p"], q["v"], q["m"]), (B8, BYTES, VIEW, MEM), entity=peek)
        q["p"], q["v"], q["m"] = pp, vv, mm
        q["r"] = q.widen(x)
    def shifted(q):  # a derived pointer used in a later block: extent 12
        if "1" not in parts: return
        q.let("q", BYTES, q.op1(O.ADDRESS_OFFSET, (q["p"],), BYTES, attributes=(4,)))
        def inner(s):
            x, s["m"] = s.op(O.CHECKED_LOAD_BITS_LE, (s["q"], s["off"], s["m"]), (B8, MEM), attributes=(1, 1))
            s["r"] = s.widen(x)
        q.if_(q.cmp(J.NE, q["mode"], 99), inner)
    def word(q):     # a four-byte access on the returned view
        if "2" not in parts: return
        pp, vv, mm = q.op(O.CALL_DIRECT, (q["p"], q["v"], q["m"]), (BYTES, VIEW, MEM), entity=same)
        q["p"], q["v"], q["m"] = pp, vv, mm
        x, q["m"] = q.op(O.CHECKED_LOAD_BITS_LE, (q["p"], q["off"], q["m"]), (B32, MEM), attributes=(4, 1))
        q["r"] = x
    def window(q):   # rebase: extent 8 from the attribute
        if "3" not in parts: return
        base = q.op1(O.POINTER_ADDRESS, (q["p"],), B32, attributes=(1,))
        w = q.op1(O.POINTER_REBASE, (q["p"], q.bin(O.ADD_WRAP, base, 2)), BYTES, attributes=(8,))
        x, q["m"] = q.op(O.CHECKED_LOAD_BITS_LE, (w, q["off"], q["m"]), (B8, MEM), attributes=(1, 1))
        q["r"] = q.widen(x)
    proc.if_(proc.cmp(J.EQ, proc["mode"], 0), direct,
             lambda q: q.if_(q.cmp(J.EQ, q["mode"], 1), shifted,
             lambda s: s.if_(s.cmp(J.EQ, s["mode"], 2), word,
             window)))
    m = proc.op1(O.CALL_FOREIGN, (proc["p"], proc["v"], proc["m"]), MEM, entity=free(E))
    code = proc.bin(O.BIT_AND, proc["r"], 127)
    process = proc.op1(O.CALL_FOREIGN, (code, proc["proc"]), PROCESS, entity=EXIT)
    proc.ret(process, m, proc["m2"])
    entry = proc.function((PROCESS, MEM, MEM))
    objects = (B1, B8, B32, B64, MEM, PROCESS, HEAP, BYTES, VIEW, *proc.graph.objects.values(), *hobj)
    return entry, objects

def build(path, parts="0123f"):
    entry, objects = main(parts)
    reader = program_store(entry, wasi_target(), objects)
    snapshot(reader, entry, wasi_target(), path)

RUNT = r'''
const fs=require("fs");const {WASI}=require("node:wasi");
const bytes=fs.readFileSync(process.argv[1]);
if(!WebAssembly.validate(bytes)){console.log("INVALID");process.exit(99)}
const mod=new WebAssembly.Module(bytes);
const cases=JSON.parse(process.argv[2]);const base=Number(process.argv[3]);const out=[];
for(const [mode,off] of cases){
 const wasi=new WASI({version:"preview1",args:["p"],env:{},returnOnExit:true});
 let inst;
 const imp=wasi.getImportObject();
 imp["xax-wasm-memory-v1"]={alloc:(n)=>base,free:()=>{}};
 imp["xax-test"]={offset:()=>off|0,mode:()=>mode};
 try{inst=new WebAssembly.Instance(mod,imp);out.push(wasi.start(inst))}
 catch(e){out.push(e instanceof WebAssembly.RuntimeError?"trap":String(e))}
}
console.log(JSON.stringify(out));
'''
def model(mode, off):
    byte = lambda i: (i * 7 + 3) & 0xFF
    off &= 0xFFFFFFFF
    if mode == 0: return "trap" if off > E - 1 else byte(off) & 127
    if mode == 1: return "trap" if off > E - 4 - 1 else byte(off + 4) & 127
    if mode == 2: return "trap" if off > E - 4 else byte(off) & 127
    return "trap" if off > 8 - 1 else byte(off + 2) & 127

if __name__ == "__main__":
    compiler = sys.argv[1]
    build("t/hvt.xax")
    rc, data = native(compiler, "t/hvt.xax")
    print("build", rc, len(data) if rc == 0 else data)
    if rc:
        sys.exit(1)
    offs = list(range(0, E + 4)) + [0x7FFFFFFF, 0x80000000, 0xFFFFFFF0, 0xFFFFFFFC, 0xFFFFFFFF]
    cases = [(mode, off) for mode in range(4) for off in offs]
    import json
    r = subprocess.run(["node", "--no-warnings", "-e", RUNT, "t/hvt.xax.wasm", json.dumps(cases), "32768"], capture_output=True, timeout=600)
    got = json.loads(r.stdout)
    bad = [(c, g, model(*c)) for c, g in zip(cases, got) if g != model(*c)]
    print("cases", len(cases), "mismatch", len(bad), bad[:8])
    r = subprocess.run(["node", "--no-warnings", "-e", RUNT, "t/hvt.xax.wasm", json.dumps([[0, 0]]), "0"], capture_output=True, timeout=600)
    print("null allocation:", r.stdout.decode().strip())

# scratch: xax-host-v1 memory on wasm32-wasi (usage: python3 hm.py <compiler> <seed>)
import sys, random, json, subprocess
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from h import *
from jm import BYTES, B32, B64, HEAP, MEM, PROCESS, ABI, EXIT
from xax_structured import Proc, B1, B8
import benchmarks.jsonmin as J
O = X.Operation
TEST = b"xax-test"
SIZE = X.foreign_function_symbol(TEST, b"size", (B32, MEM), (B64, MEM), abi=ABI)
def commit(width=B64, name=b"commit", align=4096, lib=b"xax", zeroed=True):
    return X.foreign_function_symbol(lib, name, (width, MEM), (BYTES, HEAP, MEM), abi=b"xax-host-v1",
                                     allocator=X.ForeignAllocatorContract((0,), 0, 1, align, zeroed))
def release(token, result=B64):
    return X.foreign_function_symbol(b"xax", b"free", (BYTES, token, MEM), (result, MEM), abi=b"xax-host-v1",
                                     deallocator=X.ForeignDeallocatorContract(0, 1))
def finish(proc, code, *mems):
    process = proc.op1(O.CALL_FOREIGN, (code, proc["proc"]), PROCESS, entity=EXIT)
    proc.ret(process, *mems)

def sizes_program(n, alloc):
    free = release(HEAP)
    proc = Proc((("proc", PROCESS), ("m1", MEM), ("m2", MEM)))
    m1, m2 = proc.drop("m1"), proc.drop("m2")
    for i in range(n):
        s, m2 = proc.op(O.CALL_FOREIGN, (proc.const(i, B32), m2), (B64, MEM), entity=SIZE)
        raw, owner, m1 = proc.op(O.CALL_FOREIGN, (s, m1), (BYTES, HEAP, MEM), entity=alloc)
        status, m1 = proc.op(O.CALL_FOREIGN, (raw, owner, m1), (B64, MEM), entity=free)
    s, m2 = proc.op(O.CALL_FOREIGN, (proc.const(n, B32), m2), (B64, MEM), entity=SIZE)
    finish(proc, proc.const(0, B32), m1, m2)
    entry = proc.function((PROCESS, MEM, MEM))
    return entry, (B1, B8, B32, B64, MEM, PROCESS, HEAP, BYTES, *proc.graph.objects.values())

def data_program(sizes, alloc, static=False):
    """Blocks of the given sizes, each viewed whole: a mark at both ends of each, all read back after all are written."""
    proc = Proc((("proc", PROCESS), *[("m%d" % i, MEM) for i in range(len(sizes))]))
    proc.let("code", B32, proc.const(0))
    blocks = []
    views = []
    for k, size in enumerate(sizes):
        view = X.heap_view_type(size)
        views.append(view)
        raw, owner, m = proc.op(O.CALL_FOREIGN, (proc.const(size, B64), proc.drop("m%d" % k)), (BYTES, HEAP, MEM), entity=alloc)
        p, v, m = proc.op(O.HEAP_VIEW, (raw, owner, m), (BYTES, view, MEM), attributes=(size, 1))
        proc.let("p%d" % k, BYTES, p); proc.let("v%d" % k, view, v); proc.let("mm%d" % k, MEM, m)
    def check(address, expected, k):
        x, proc["mm%d" % k] = proc.op(O.CHECKED_LOAD_BITS_LE, (proc["p%d" % k], proc.const(address, B32), proc["mm%d" % k]), (B8, MEM), attributes=(1, 1))
        proc["code"] = proc.bin(O.BIT_OR, proc["code"], proc.bin(O.BIT_XOR, proc.widen(x), proc.const(expected)))
    def put(address, value, k):
        proc["mm%d" % k] = proc.op1(O.CHECKED_STORE_BITS_LE, (proc["p%d" % k], proc.const(address, B32), proc.const(value, B8), proc["mm%d" % k]), MEM, attributes=(1, 1))
    for k, size in enumerate(sizes):
        put(0, 0, k); put(size - 1, 0, k)
    for k, size in enumerate(sizes):
        check(0, 0, k)
        put(0, 2 * k + 1, k); put(size - 1, 2 * k + 2, k)
    for k, size in enumerate(sizes):
        check(0, 2 * k + 1 if size > 1 else 2 * k + 2, k); check(size - 1, 2 * k + 2, k)
    mems = []
    for k, size in enumerate(sizes):
        status, m = proc.op(O.CALL_FOREIGN, (proc.drop("p%d" % k), proc.drop("v%d" % k), proc.drop("mm%d" % k)), (B64, MEM), entity=release(views[k]))
        proc["code"] = proc.bin(O.BIT_OR, proc["code"], proc.op1(O.INT_TRUNCATE, (status,), B32))
        mems.append(m)
    finish(proc, proc["code"], *mems)
    entry = proc.function((PROCESS, *[MEM] * len(sizes)))
    return entry, (B1, B8, B32, B64, MEM, PROCESS, HEAP, BYTES, *views, *proc.graph.objects.values())

RUN = '''
const fs=require("fs");const {WASI}=require("node:wasi");
const bytes=fs.readFileSync(process.argv[1]);const sizes=JSON.parse(process.argv[2]);
if(!WebAssembly.validate(bytes)){console.error("INVALID");process.exit(99)}
const wasi=new WASI({version:"preview1",args:["p"],env:{},returnOnExit:true});
const seen=[];let i;
const imports={...wasi.getImportObject(),"xax-test":{size:(k)=>{seen.push(i.exports.memory.buffer.byteLength/65536);return BigInt.asIntN(64,BigInt(sizes[k]||"0"));}}};
i=new WebAssembly.Instance(new WebAssembly.Module(bytes),imports);
let code;try{code=wasi.start(i)}catch(e){code="trap:"+e.message}
console.log(JSON.stringify({code,seen,pages:i.exports.memory.buffer.byteLength/65536}));
'''
def build(compiler, built, name):
    entry, objects = built
    reader = program_store(entry, wasi_target(), objects)
    snapshot(reader, entry, wasi_target(), "hm/%s.xax" % name)
    return native(compiler, "hm/%s.xax" % name)
def run(name, sizes=()):
    r = subprocess.run(["node", "--no-warnings", "-e", RUN, "hm/%s.xax.wasm" % name, json.dumps([str(s) for s in sizes])], capture_output=True, timeout=600)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)

def model(pages, size):
    """Pages of memory after commit(size) when the host grants what the memory type allows."""
    if size == 0 or size >= 1 << 32:
        return pages
    want = (size + 65535) // 65536
    return pages + want if pages + want <= 65536 else pages

if __name__ == "__main__":
    compiler, seed = sys.argv[1:3]
    bad = 0
    n = 24
    rc, out = build(compiler, sizes_program(n, commit()), "sizes")
    print("sizes build", rc, len(out) if rc == 0 else out)
    edges = [1, 0, 65535, 65536, 65537, 131072, 131073, 1 << 32, (1 << 32) + 1, 1 << 63, (1 << 64) - 1, (1 << 48) + 5,
             (1 << 32) - 1, 0xFFFF0000, 0xFFFF0001, 2, 4096, 100000]
    rnd = random.Random(1)
    calls = 0
    for trial in range(8):
        sizes = (edges + [rnd.choice([rnd.randrange(1, 1 << 20), rnd.randrange(1 << 32, 1 << 64), rnd.randrange(0, 70000)]) for _ in range(n)])
        rnd.shuffle(sizes)
        if trial == 0:
            sizes = edges + [5] * n
        sizes = sizes[:n]
        got = run("sizes", sizes)
        pages, expect = 1, [1]
        for s in sizes:
            pages = model(pages, s)
            expect.append(pages)
        calls += n
        if got["code"] != 0 or got["seen"] != expect:
            bad += 1
            print("MISMATCH", trial, got, expect)
    print("sizes:", calls, "allocations,", bad, "bad runs")
    for name, sizes in (("data", [200000, 65536, 1, 65537, 3]), ("one", [1])):
        rc, out = build(compiler, data_program(sizes, commit()), name)
        print(name, "build", rc, len(out) if rc == 0 else out, run(name) if rc == 0 else "")
    for name, alloc in (("reserve", commit(name=b"reserve", align=65536, lib=b"host")),):
        rc, out = build(compiler, data_program([70000, 8], alloc), name)
        print(name, "build", rc, len(out) if rc == 0 else out, run(name) if rc == 0 else "")
    # a refused allocation is null: the view traps, and nothing below is touched
    for k, size in enumerate(((1 << 32), 0xFFFF0001, 0xFFFFFFFE)):
        entry_built = None
        proc = Proc((("proc", PROCESS), ("m1", MEM)))
        raw, owner, m = proc.op(O.CALL_FOREIGN, (proc.const(size, B64), proc.drop("m1")), (BYTES, HEAP, MEM), entity=commit())
        view = X.heap_view_type(16)
        p, v, m = proc.op(O.HEAP_VIEW, (raw, owner, m), (BYTES, view, MEM), attributes=(16, 1))
        status, m = proc.op(O.CALL_FOREIGN, (p, v, m), (B64, MEM), entity=release(view))
        finish(proc, proc.const(0, B32), m)
        entry = proc.function((PROCESS, MEM))
        rc, out = build(compiler, (entry, (B1, B8, B64, B32, MEM, PROCESS, HEAP, BYTES, view, *proc.graph.objects.values())), "null%d" % k)
        print("null", hex(size), "build", rc, run("null%d" % k) if rc == 0 else out)
    # declarations the wasm family does not own stay rejected, by name
    for name, alloc in (("width32", commit(B32)), ("align", commit(align=1 << 17)), ("member", commit(name=b"commit2")), ("member3", commit(name=b"grow"))):
        try:
            built = sizes_program(1, alloc) if name != "width32" else data_program([4], commit())
            if name == "width32":
                free = release(HEAP)
                proc = Proc((("proc", PROCESS), ("m1", MEM)))
                raw, owner, m = proc.op(O.CALL_FOREIGN, (proc.const(4, B32), proc.drop("m1")), (BYTES, HEAP, MEM), entity=alloc)
                status, m = proc.op(O.CALL_FOREIGN, (raw, owner, m), (B64, MEM), entity=free)
                finish(proc, proc.const(0, B32), m)
                built = (proc.function((PROCESS, MEM)), (B1, B8, B64, B32, MEM, PROCESS, HEAP, BYTES, *proc.graph.objects.values()))
            rc, out = build(compiler, built, name)
            src, sout = native(seed, "hm/%s.xax" % name)
            print(name, "new", rc, out if rc else len(out), "| seed", src, getattr(sout, "rule", None) or (sout if src != 1 else sout))
        except X.XaxError as e:
            print(name, "reference verify:", e.diagnostic.rule)

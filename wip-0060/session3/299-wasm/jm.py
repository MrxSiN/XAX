# scratch construction: jsonmin with a wasm32-wasi process entry; parser functions are benchmarks/jsonmin.py's unchanged
import sys; sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm"); from h import *
import benchmarks.jsonmin as J
from xax_compiler import (Operation as O, Permission, pointer_type, heap_view_type, memory_effect_type, effect_type, EffectDomain,
    heap_owner_type, stack_owner_type, foreign_function_symbol, ForeignAllocatorContract, ForeignDeallocatorContract, group_member_function)
from xax_structured import Proc, B1, B8, B32, B64

MEM = J.MEM
FS, PROCESS = effect_type(EffectDomain.FILESYSTEM, 0), effect_type(EffectDomain.SYSCALL, 0)
HEAP, OWNER = heap_owner_type(), stack_owner_type()
BYTES = J.BYTES
READ_BYTES = pointer_type(B8, Permission.READ, 1, space=2)
P32 = pointer_type(B32, Permission.READ_WRITE, 4)
P32R = pointer_type(B32, Permission.READ, 4)
ABI = b"wasm32-import"
WASI = b"wasi_snapshot_preview1"
LIB = b"xax-wasm-memory-v1"   # the step-2 heap-view tests use these host imports
ALLOC = foreign_function_symbol(LIB, b"alloc", (B32, MEM), (BYTES, HEAP, MEM), abi=ABI, allocator=ForeignAllocatorContract((0,), 0, 1, 16, True))
def free(extent):
    return foreign_function_symbol(LIB, b"free", (BYTES, heap_view_type(extent), MEM), (MEM,), abi=ABI, deallocator=ForeignDeallocatorContract(0, 1))
# the program itself takes its two buffers from the portable host memory ABI
COMMIT = foreign_function_symbol(b"xax", b"commit", (B64, MEM), (BYTES, HEAP, MEM), abi=b"xax-host-v1", allocator=ForeignAllocatorContract((0,), 0, 1, 4096, True))
def release(extent):
    return foreign_function_symbol(b"xax", b"free", (BYTES, heap_view_type(extent), MEM), (B64, MEM), abi=b"xax-host-v1", deallocator=ForeignDeallocatorContract(0, 1))
FD_READ = foreign_function_symbol(WASI, b"fd_read", (B32, P32R, B32, P32, MEM, MEM), (B32, MEM, MEM), abi=ABI)
FD_WRITE = foreign_function_symbol(WASI, b"fd_write", (B32, P32R, B32, P32, MEM, MEM), (B32, MEM, MEM), abi=ABI)
EXIT = foreign_function_symbol(WASI, b"proc_exit", (B32, PROCESS), (PROCESS,), abi=ABI)
EBADF_OK = 0

def build(capacity=J.CAPACITY, chunk=J.CHUNK):
    INPUT_EXTENT, IN_VIEW, OUT_VIEW = J.INPUT_EXTENT, J.IN_VIEW, J.OUT_VIEW
    h = J.helpers()
    group, index, group_objects = J.parser_group(h)
    value = group_member_function(group, index["value"])
    proc = Proc((("proc", PROCESS), ("fs", FS), ("m1", MEM), ("m2", MEM)))

    def mapping(memory, extent, view, name):
        raw, owner, effect = proc.op(O.CALL_FOREIGN, (proc.const(extent, B64), proc.drop(memory)), (BYTES, HEAP, MEM), entity=COMMIT)
        p, v, m = proc.op(O.HEAP_VIEW, (raw, owner, effect), (BYTES, view, MEM), attributes=(extent, 1))
        for suffix, value_, type_ in (("p", p, BYTES), ("v", v, view), ("m", m, MEM)):
            proc.let(name + suffix, type_, value_)

    mapping("m1", INPUT_EXTENT, IN_VIEW, "i")
    mapping("m2", J.CAPACITY + 1, OUT_VIEW, "o")
    # One iovec (buffer address, length) and the transferred count, in one stack slot of three words.
    w0, owner, smem = proc.op(O.STACK_ALLOC, (), (P32, OWNER, MEM), attributes=(12, 4))
    proc.let("w0", P32, w0); proc.let("so", OWNER, owner); proc.let("sm", MEM, smem)
    proc.let("w1", P32, proc.op1(O.ADDRESS_OFFSET, (w0,), P32, attributes=(4,)))
    proc.let("w2", P32, proc.op1(O.ADDRESS_OFFSET, (w0,), P32, attributes=(8,)))
    for name in ("w0", "w1", "w2"):
        proc["sm"] = proc.op1(O.STORE_BITS_LE, (proc[name], proc.const(0, B32), proc["sm"]), MEM, attributes=(4, 4))
    proc.let("total", B32, proc.const(0))
    proc.let("reading", B1, proc.const(1, B1))
    proc.let("code", B32, proc.const(J.EXIT_OK))
    base = proc.op1(O.POINTER_ADDRESS, (proc["ip"],), B32, attributes=(1,))

    def transfer(p, declaration, fd, buffer_address, length, buffer_memory):
        p["sm"] = p.op1(O.STORE_BITS_LE, (p["w0"], buffer_address, p["sm"]), MEM, attributes=(4, 4))
        p["sm"] = p.op1(O.STORE_BITS_LE, (p["w1"], length, p["sm"]), MEM, attributes=(4, 4))
        iov = p.op1(O.POINTER_CAST, (p["w0"],), P32R)
        errno, p["sm"], p[buffer_memory] = p.op(O.CALL_FOREIGN, (p.const(fd), iov, p.const(1), p["w2"], p["sm"], p[buffer_memory]), (B32, MEM, MEM), entity=declaration)
        count, p["sm"] = p.op(O.LOAD_BITS_LE, (p["w2"], p["sm"]), (B32, MEM), attributes=(4, 4))
        return errno, count

    def read_chunk(p):
        address = p.bin(O.ADD_WRAP, base, p["total"], B32)
        window = p.op1(O.POINTER_REBASE, (p["ip"], address), BYTES, attributes=(J.CHUNK,))
        exposed = p.op1(O.POINTER_ADDRESS, (window,), B32, attributes=(1,))
        errno, count = transfer(p, FD_READ, 0, exposed, p.const(J.CHUNK), "im")

        def stop(q):
            q["code"] = q.const(J.EXIT_TOO_LARGE)
            q["reading"] = q.const(0, B1)

        def ok(q):
            def got(r):
                r["total"] = r.bin(O.ADD_WRAP, r["total"], count)
                r.if_(r.cmp(J.GT, r["total"], J.CAPACITY), stop)
            q.if_(q.cmp(J.EQ, count, 0), lambda r: r.__setitem__("reading", r.const(0, B1)), lambda r: r.if_(r.cmp(J.GT, count, J.CHUNK), stop, got))

        p.if_(p.cmp(J.EQ, errno, 0), ok, stop)

    proc.while_(lambda p: p.cmp(J.NE, p.widen(p["reading"]), 0), read_chunk)
    proc.let("where", B32, proc.const(0))

    def parse(p):
        state, *results = p.op(O.CALL_DIRECT, (p.const(0), p.const(0, B64), *J._views_of(p)), J.STATE, entity=value)
        J._take_entry_views(p, results)

        def trailing(q):
            after, *results = q.op(O.CALL_DIRECT, (state, *J._views_of(q)), J.STATE, entity=h.whitespace)
            J._take_entry_views(q, results)
            position = J._low(q, after)
            q["where"] = J._high(q, after)
            q.if_(q.cmp(J.NE, position, q["total"]), lambda r: (r.__setitem__("code", r.const(J.EXIT_INVALID)), r.__setitem__("where", position)))

        def failed(q):
            q["code"] = q.const(J.EXIT_INVALID)
            q["where"] = J._low(q, state)

        p.if_(J._failed(p, state), failed, trailing)

    proc.if_(proc.cmp(J.EQ, proc["code"], J.EXIT_OK), parse)

    def write(p, fd, length):
        # fd_write may write fewer bytes than asked: repeat until all are written; a failure ends the loop.
        p.let("done_", B32, p.const(0))
        p.let("left", B32, length)

        def step(q):
            readable = q.op1(O.POINTER_ADDRESS, (q["op"],), B32, attributes=(1,))
            address = q.bin(O.ADD_WRAP, readable, q["done_"])
            errno, count = transfer(q, FD_WRITE, fd, address, q["left"], "om")
            def bad(r):
                r["left"] = r.const(0)
                r["code"] = r.const(J.EXIT_TOO_LARGE)
            def good(r):
                r["done_"] = r.bin(O.ADD_WRAP, r["done_"], count)
                r["left"] = r.bin(O.SUB_WRAP, r["left"], count)
            q.if_(q.cmp(J.NE, errno, 0), bad, good)

        p.while_(lambda q: q.cmp(J.NE, q["left"], 0), step)

    def success(p):
        p["om"] = p.op1(O.CHECKED_STORE_BITS_LE, (p["op"], p["where"], p.const(0x0A, B8), p["om"]), MEM, attributes=(1, 1))
        write(p, 1, p.bin(O.ADD_WRAP, p["where"], 1))

    def invalid(p):
        position = p["where"]
        for offset, byte in enumerate(J.MESSAGE):
            p["om"] = p.op1(O.CHECKED_STORE_BITS_LE, (p["op"], p.const(offset), p.const(byte, B8), p["om"]), MEM, attributes=(1, 1))
        p.let("digits", B32, p.const(1))
        p.let("scan", B32, position)
        p.while_(lambda q: q.cmp(J.GE, q["scan"], 10), lambda q: (q.__setitem__("scan", q.bin(O.UDIV, q["scan"], 10)), q.__setitem__("digits", q.bin(O.ADD_WRAP, q["digits"], 1))))
        p.let("k", B32, p["digits"])
        p.let("v", B32, position)

        def digit(q):
            q["k"] = q.bin(O.SUB_WRAP, q["k"], 1)
            ascii_ = q.op1(O.INT_TRUNCATE, (q.bin(O.ADD_WRAP, q.bin(O.UREM, q["v"], 10), 0x30),), B8)
            q["om"] = q.op1(O.CHECKED_STORE_BITS_LE, (q["op"], q.bin(O.ADD_WRAP, q["k"], len(J.MESSAGE)), ascii_, q["om"]), MEM, attributes=(1, 1))
            q["v"] = q.bin(O.UDIV, q["v"], 10)

        p.while_(lambda q: q.cmp(J.NE, q["k"], 0), digit)
        end = p.bin(O.ADD_WRAP, p["digits"], len(J.MESSAGE))
        p["om"] = p.op1(O.CHECKED_STORE_BITS_LE, (p["op"], end, p.const(0x0A, B8), p["om"]), MEM, attributes=(1, 1))
        write(p, 2, p.bin(O.ADD_WRAP, end, 1))

    proc.if_(proc.cmp(J.EQ, proc["code"], J.EXIT_OK), success, lambda p: p.if_(p.cmp(J.EQ, p["code"], J.EXIT_INVALID), invalid))
    proc["sm"]
    proc.block.op(O.STACK_END, (proc.drop("so"), proc.drop("sm")), ())
    for name, extent in (("i", INPUT_EXTENT), ("o", J.CAPACITY + 1)):
        _status, proc[name + "m"] = proc.op(O.CALL_FOREIGN, (proc[name + "p"], proc[name + "v"], proc[name + "m"]), (B64, MEM), entity=release(extent))
    process = proc.op1(O.CALL_FOREIGN, (proc["code"], proc["proc"]), PROCESS, entity=EXIT)
    proc.ret(process, proc["fs"], proc["im"], proc["om"])
    entry = proc.function((PROCESS, FS, MEM, MEM))
    types = (B1, B8, B32, B64, MEM, FS, PROCESS, HEAP, OWNER, BYTES, READ_BYTES, P32, P32R, IN_VIEW, OUT_VIEW)
    objects = (*types, *proc.graph.objects.values(), *group_objects, value, *h.objects)
    return entry, objects

if __name__ == "__main__":
    import time
    t = time.time()
    entry, objects = build()
    reader = program_store(entry, wasi_target(), objects)
    open("t/jm-program.xax", "wb").write(reader.data)
    print("program", len(reader.data), time.time() - t)
    snapshot(reader, entry, wasi_target(), "t/jm.xax")
    print("snapshot", time.time() - t)
def why():
    entry, objects = build()
    try:
        program_store(entry, wasi_target(), objects)
    except X.XaxError as e:
        print(e.diagnostic)

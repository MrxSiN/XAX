import sys, random; sys.path.insert(0,'.'); exec(open('rb.py').read().split('for load in')[0])
from xax_wasm import compile_wasm_bound_target
def prog2(extent, off, align, w=B32):
    P = X.pointer_type(B8 if align == 1 else B32, X.Permission.READ_WRITE, align)
    proc = Proc((("proc", PROCESS),))
    s, o, m = proc.op(O.STACK_ALLOC, (), (P, OWNER, MEM), attributes=(64, align))
    for k in range(0, 64, align):
        q = proc.op1(O.ADDRESS_OFFSET, (s,), P, attributes=(k,)) if k else s
        m = proc.op1(O.STORE_BITS_LE, (q, proc.const(k + 5, B8 if align == 1 else B32), m), MEM, attributes=(align, align))
    base = proc.op1(O.POINTER_ADDRESS, (s,), B32, attributes=(1,))
    r = proc.op1(O.POINTER_REBASE, (s, proc.op1(O.ADD_WRAP, (base, proc.const(off, B32)), B32)), P, attributes=(extent,))
    x, m = proc.op(O.LOAD_BITS_LE, (r, m), (B8 if align == 1 else B32, MEM), attributes=(align, align))
    proc.block.op(O.STACK_END, (o, m), ())
    process = proc.op1(O.CALL_FOREIGN, (proc.widen(x) if align == 1 else x, proc["proc"]), PROCESS, entity=EXIT)
    proc.ret(process)
    entry = proc.function((PROCESS,))
    return entry, (B8, B32, PROCESS, P, OWNER, *proc.graph.objects.values())
n = bad = traps = 0
for align in (1, 4):
    for extent in (4, 8, 60, 64):
        for off in sorted({0, 1, align, 64 - extent, 64 - extent + 1, 64 - extent + align, 70, 0xFFFFFFFF, 0xFFFFFFFC}):
            entry, objs = prog2(extent, off, align)
            reader = program_store(entry, wasi_target(), objs)
            ref = compile_wasm_bound_target(reader, entry.cid, wasi_target()).artifact_bytes
            snapshot(reader, entry, wasi_target(), "t/rbd.xax")
            rc, data = native(sys.argv[1], "t/rbd.xax")
            n += 1
            if rc != 0 or data != ref:
                bad += 1; print("diff", align, extent, off, rc, data if rc else len(data))
            else:
                p = run_wasi("t/rbd.xax.wasm")
                span = 64 - extent
                expect_trap = not (off <= span and off % align == 0)
                trapped = b"RuntimeError" in p.stderr
                if not trapped and p.returncode != (off + 5) & 255:
                    bad += 1; print("value", align, extent, off, p.returncode)
                traps += trapped
                if trapped != expect_trap:
                    bad += 1; print("run", align, extent, off, p.returncode, p.stderr[:200])
print("cases", n, "bad", bad, "traps", traps)

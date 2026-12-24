exec(open('hm.py').read().split('if __name__')[0])
compiler, seed = sys.argv[1:3]
def one(name, alloc, free, extra_input=False):
    proc = Proc((("proc", PROCESS), ("m1", MEM)))
    ins = (proc.const(4, B64), proc.const(4, B64), proc.drop("m1")) if extra_input else (proc.const(4, B64), proc.drop("m1"))
    raw, owner, m = proc.op(O.CALL_FOREIGN, ins, (BYTES, HEAP, MEM), entity=alloc)
    result = free[1]
    out = proc.op(O.CALL_FOREIGN, (raw, owner, m), (result, MEM) if result else (MEM,), entity=free[0])
    finish(proc, proc.const(0, B32), out[-1])
    entry = proc.function((PROCESS, MEM))
    try:
        reader = program_store(entry, wasi_target(), (B1, B8, B64, B32, MEM, PROCESS, HEAP, BYTES, *proc.graph.objects.values()))
    except X.XaxError as e:
        return print(name, "reference verify:", e.diagnostic.rule)
    snapshot(reader, entry, wasi_target(), "hm/%s.xax" % name)
    rc, out = native(compiler, "hm/%s.xax" % name)
    got = run(name) if rc == 0 else getattr(out, "rule", out)
    src, sout = native(seed, "hm/%s.xax" % name)
    print(name, "new", rc, got, "| seed", src, getattr(sout, "rule", sout))
def free(result=B64, name=b"free", abi=b"xax-host-v1"):
    outs = (result, MEM) if result else (MEM,)
    return (X.foreign_function_symbol(b"xax", name, (BYTES, HEAP, MEM), outs, abi=abi, deallocator=X.ForeignDeallocatorContract(0, 1)), result)
two = X.foreign_function_symbol(b"xax", b"commit", (B64, B64, MEM), (BYTES, HEAP, MEM), abi=b"xax-host-v1", allocator=X.ForeignAllocatorContract((0,), 0, 1, 4096, True))
prod = X.foreign_function_symbol(b"xax", b"commit", (B64, B64, MEM), (BYTES, HEAP, MEM), abi=b"xax-host-v1", allocator=X.ForeignAllocatorContract((0, 1), 0, 1, 4096, True))
one("base", commit(), free())
one("free32", commit(), free(B32))
one("freevoid", commit(), free(None))
one("freename", commit(), free(name=b"fre"))
one("twoinputs", two, free(), True)
one("product", prod, free(), True)
one("longlib", commit(lib=b"l" * 100), free())

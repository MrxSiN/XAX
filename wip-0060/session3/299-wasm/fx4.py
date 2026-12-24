exec(open('hm.py').read().split('if __name__')[0])
SIZES = (200000, 65536, 3)
def main():
    alloc = commit()
    proc = Proc((("proc", PROCESS), *[("m%d" % i, MEM) for i in range(len(SIZES))]))
    proc.let("sum", B32, proc.const(0))
    views = [X.heap_view_type(n) for n in SIZES]
    for k, size in enumerate(SIZES):
        raw, owner, m = proc.op(O.CALL_FOREIGN, (proc.const(size, B64), proc.drop("m%d" % k)), (BYTES, HEAP, MEM), entity=alloc)
        p, v, m = proc.op(O.HEAP_VIEW, (raw, owner, m), (BYTES, views[k], MEM), attributes=(size, 1))
        proc.let("p%d" % k, BYTES, p); proc.let("v%d" % k, views[k], v); proc.let("mm%d" % k, MEM, m)
    for k, size in enumerate(SIZES):               # both ends of every block, all written before any is read
        for address, value in ((0, 11 * k + 5), (size - 1, 11 * k + 9)):
            proc["mm%d" % k] = proc.op1(O.CHECKED_STORE_BITS_LE, (proc["p%d" % k], proc.const(address, B32), proc.const(value, B8), proc["mm%d" % k]), MEM, attributes=(1, 1))
    for k, size in enumerate(SIZES):
        for address in (0, size - 1):
            x, proc["mm%d" % k] = proc.op(O.CHECKED_LOAD_BITS_LE, (proc["p%d" % k], proc.const(address, B32), proc["mm%d" % k]), (B8, MEM), attributes=(1, 1))
            proc["sum"] = proc.bin(O.ADD_WRAP, proc["sum"], proc.widen(x))
    mems = []
    for k, size in enumerate(SIZES):
        status, m = proc.op(O.CALL_FOREIGN, (proc.drop("p%d" % k), proc.drop("v%d" % k), proc.drop("mm%d" % k)), (B64, MEM), entity=release(views[k]))
        proc["sum"] = proc.bin(O.ADD_WRAP, proc["sum"], proc.op1(O.INT_TRUNCATE, (status,), B32))
        mems.append(m)
    finish(proc, proc.bin(O.UREM, proc["sum"], 101), *mems)
    entry = proc.function((PROCESS, *[MEM] * len(SIZES)))
    return entry, (B1, B8, B32, B64, MEM, PROCESS, HEAP, BYTES, *views, *proc.graph.objects.values())
entry, objs = main()
reader = program_store(entry, wasi_target(), objs)
snapshot(reader, entry, wasi_target(), "t/wasm-host-memory.xax")
print("expected", sum(11 * k + 5 + 11 * k + 9 for k in range(3)) % 101)

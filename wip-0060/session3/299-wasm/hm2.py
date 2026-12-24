exec(open('hm.py').read().split('if __name__')[0])
def null(size):
    proc = Proc((("proc", PROCESS), ("m1", MEM)))
    raw, owner, m = proc.op(O.CALL_FOREIGN, (proc.const(size, B64), proc.drop("m1")), (BYTES, HEAP, MEM), entity=commit())
    view = X.heap_view_type(16)
    p, v, m = proc.op(O.HEAP_VIEW, (raw, owner, m), (BYTES, view, MEM), attributes=(16, 1))
    status, m = proc.op(O.CALL_FOREIGN, (p, v, m), (B64, MEM), entity=release(view))
    finish(proc, proc.const(0, B32), m)
    return proc.function((PROCESS, MEM)), (B1, B8, B64, B32, MEM, PROCESS, HEAP, BYTES, view, *proc.graph.objects.values())
def const(value):
    proc = Proc((("proc", PROCESS),))
    x = proc.op1(O.INT_TRUNCATE, (proc.const(value, B64),), B32)
    finish(proc, x)
    return proc.function((PROCESS,)), (B1, B8, B64, B32, PROCESS, *proc.graph.objects.values())
for name, built in (("c63", const(1 << 63)), ("c62", const(1 << 62)), ("cm", const((1 << 64) - 1)), ("f", null(0xFFFFFFFF))):
    try:
        entry, objs = built
        reader = program_store(entry, wasi_target(), objs)
        snapshot(reader, entry, wasi_target(), "hm/%s.xax" % name)
        rc, out = native(sys.argv[1], "hm/%s.xax" % name)
        src, sout = native(sys.argv[2], "hm/%s.xax" % name)
        print(name, rc, src)
    except X.XaxError as e:
        d = e.diagnostic; print(name, d.rule, d.expected, d.actual)

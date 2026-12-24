import sys; sys.path.insert(0,'.'); exec(open('hvt.py').read().split('RUNT')[0])
import xax_graph_builder as GB
GB.verify_store = lambda *a, **k: None
import xax_build as XB; VS, VO = X.verify_store, XB.verify_object; XB.verify_object = lambda *a, **k: None; XB.verify_store = lambda *a, **k: None
def prog(extent=16, join=False):
    V = X.heap_view_type(extent)
    proc = Proc((("proc", PROCESS), ("m1", MEM)))
    raw, owner, effect = proc.op(O.CALL_FOREIGN, (proc.const(E, B32), proc.drop("m1")), (BYTES, HEAP, MEM), entity=ALLOC)
    p, v, m = proc.op(O.HEAP_VIEW, (raw, owner, effect), (BYTES, V, MEM), attributes=(extent, 1))
    proc.let("p", BYTES, p); proc.let("v", V, v); proc.let("m", MEM, m)
    proc.let("q", BYTES, p); proc.let("r", B32, proc.const(0))
    if join:
        proc.if_(proc.cmp(J.EQ, proc.const(1), 1), lambda s: s.__setitem__("q", s.op1(O.ADDRESS_OFFSET, (s["p"],), BYTES, attributes=(4,))))
    x, proc["m"] = proc.op(O.CHECKED_LOAD_BITS_LE, (proc["q"], proc.const(13, B32), proc["m"]), (B8, MEM), attributes=(1, 1))
    proc["r"] = proc.widen(x)
    m = proc.op1(O.CALL_FOREIGN, (proc["p"], proc["v"], proc["m"]), MEM, entity=free(extent))
    process = proc.op1(O.CALL_FOREIGN, (proc["r"], proc["proc"]), PROCESS, entity=EXIT)
    proc.ret(process, m)
    entry = proc.function((PROCESS, MEM))
    return entry, (B1, B8, B32, B64, MEM, PROCESS, HEAP, BYTES, V, ALLOC, free(extent), EXIT, *proc.graph.objects.values())
for name, kw in (("ok", {}), ("join", {"join": True}), ("big", {"extent": 32})):
    entry, objs = prog(**kw)
    reader = program_store(entry, wasi_target(), objs)
    snapshot(reader, entry, wasi_target(), "t/ng.xax")
    for c in sys.argv[1:]:
        rc, d = native(c, "t/ng.xax")
        print(name, c, rc, (d.rule, d.expected, d.actual) if rc == 1 else len(d))
    try:
        VS(reader); print(name, "ref verifies")
    except X.XaxError as e:
        print(name, "ref", e.diagnostic.rule)

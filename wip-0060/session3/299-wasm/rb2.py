import sys; sys.path.insert(0,'.'); from hvt import *
from jm import OWNER
P8 = X.pointer_type(B8, X.Permission.READ_WRITE, 1)
def prog(load):
    proc = Proc((("proc", PROCESS),))
    s, o, m = proc.op(O.STACK_ALLOC, (), (P8, OWNER, MEM), attributes=(16, 1))
    for k in range(16):
        q = proc.op1(O.ADDRESS_OFFSET, (s,), P8, attributes=(k,)) if k else s
        m = proc.op1(O.STORE_BITS_LE, (q, proc.const(k * 7 + 3, B8), m), MEM, attributes=(1, 1))
    base = proc.op1(O.POINTER_ADDRESS, (s,), B32, attributes=(1,))
    w = proc.op1(O.POINTER_REBASE, (s, proc.op1(O.ADD_WRAP, (base, proc.const(2, B32)), B32)), P8, attributes=(8,)) if REBASE else s
    if load:
        x, m = proc.op(O.CHECKED_LOAD_BITS_LE, (w, proc.const(3, B32), m), (B8, MEM), attributes=(1, 1))
    else:
        x, m = proc.op(O.LOAD_BITS_LE, (w, m), (B8, MEM), attributes=(1, 1))
    proc.block.op(O.STACK_END, (o, m), ())
    process = proc.op1(O.CALL_FOREIGN, (proc.widen(x), proc["proc"]), PROCESS, entity=EXIT)
    proc.ret(process)
    entry = proc.function((PROCESS,))
    return entry, (B8, B32, PROCESS, P8, OWNER, *proc.graph.objects.values())
for load, REBASE in ((False,False),(False,True)):
    globals()['REBASE']=REBASE
    entry, objs = prog(load)
    try:
        reader = program_store(entry, wasi_target(), objs)
    except X.XaxError as e:
        print(load, "ref", e.diagnostic.rule); continue
    snapshot(reader, entry, wasi_target(), "t/rb.xax")
    for c in sys.argv[1:]:
        r = native(c, "t/rb.xax")
        code = None
        if r[0] == 0: code = run_wasi("t/rb.xax.wasm").returncode
        print(load, c, r[0], r[1] if r[0] == 1 else "", code)

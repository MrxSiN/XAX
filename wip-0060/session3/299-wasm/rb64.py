import sys; sys.path.insert(0,'.'); exec(open('rbd.py').read().split('n = bad')[0])
P = P8
proc = Proc((("proc", PROCESS),))
s, o, m = proc.op(O.STACK_ALLOC, (), (P, OWNER, MEM), attributes=(16, 1))
for k in range(16):
    q = proc.op1(O.ADDRESS_OFFSET, (s,), P, attributes=(k,)) if k else s
    m = proc.op1(O.STORE_BITS_LE, (q, proc.const(5, B8), m), MEM, attributes=(1, 1))
r = proc.op1(O.POINTER_REBASE, (s, proc.const(0, B64)), P, attributes=(1,))
x, m = proc.op(O.LOAD_BITS_LE, (r, m), (B8, MEM), attributes=(1, 1))
proc.block.op(O.STACK_END, (o, m), ())
process = proc.op1(O.CALL_FOREIGN, (proc.widen(x), proc["proc"]), PROCESS, entity=EXIT)
proc.ret(process)
entry = proc.function((PROCESS,))
reader = program_store(entry, wasi_target(), (B8, B32, B64, PROCESS, P, OWNER, *proc.graph.objects.values()))
try:
    compile_wasm_bound_target(reader, entry.cid, wasi_target())
except X.XaxError as e:
    ref = e.diagnostic
snapshot(reader, entry, wasi_target(), "t/rb64.xax")
rc, d = native(sys.argv[1], "t/rb64.xax")
print(rc, d if rc == 1 else "")
print(ref)

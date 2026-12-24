import sys
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from mv import *
def group1():
    res = (B64,)
    def member(other):
        p = Proc((("n", B32), ("acc", B64)))
        p.if_(p.cmp(EQ, p["n"], 0), lambda q: q.ret(q["acc"]))
        acc = p.bin(O.ADD_WRAP, p["acc"], 1 + other, B64)
        a, = p.group_call(other, (p.bin(O.SUB_WRAP, p["n"], 1), acc), res)
        p.ret(p.bin(O.BIT_XOR, a, 7, B64))
        return X.RecursionMember(p.fragment(), (B32, B64), res), list(p.graph.objects.values())
    for order in (0, 1):
        built = [member(1), member(0)] if order == 0 else [member(0), member(1)]
        members = [m for m, _ in built]
        objects = {o.cid: o for m, extra in built for o in (*extra, m.graph)}
        objects.update((o.cid, o) for o in (B32, B64))
        if X.canonical_recursion_order(members, objects.__getitem__) == (0, 1):
            g = X.recursion_group(members)
            return g, [*objects.values(), g]
g, o3 = group1()
f0 = X.group_member_function(g, 0); f1 = X.group_member_function(g, 1)
for both in (0,):
    p = Proc((("a", B64),))
    r, = p.op(O.CALL_DIRECT, (p.const(5, B32), p["a"]), (B64,), entity=f0)
    if both:
        r, = p.op(O.CALL_DIRECT, (p.const(3, B32), r), (B64,), entity=f1)
    p.ret(r)
    main = p.function((B64,))
    objects = {o.cid: o for o in (*o3, f0, *([f1] if both else []), *p.graph.objects.values(), B32, B64)}
    for ops in ((),):
        _, (st, out) = build(sys.argv[1], main, list(objects.values()), plain_target(ops), "mv/p6.xax")
        print("members stored", 1 + both, "op4 listed", bool(ops), st, out if st else len(out))

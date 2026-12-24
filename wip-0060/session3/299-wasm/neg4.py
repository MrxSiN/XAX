import sys
exec(open("/tmp/claude-0/s/814335570761/scratchpad/k-wasm/neg.py").read().split("target = plain_target")[0])
for t in (X.wasm32_target(), plain_target(())):
    for T in (B32, B64):
        leaf = Proc((("x", T),)); leaf.ret(leaf["x"], leaf["x"]); g = leaf.function((T, T))
        p = Proc((("a", T),)); a, b = p.op(O.CALL_DIRECT, (p["a"],), (T, T), entity=g); p.ret(p.bin(O.ADD_WRAP, a, b, T)); main = p.function((T,))
        try:
            show("pair %s" % t.cid.hex()[:6], main, [*leaf.graph.objects.values(), g, *p.graph.objects.values(), T], t)
        except Exception as e:
            print(type(e).__name__, str(e)[:100])

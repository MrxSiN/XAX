# scratch probes for the one-machine-result rule of foreign declarations (usage: python3 ab.py <compiler> [<compiler>...])
import sys
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
from h import *
O = X.Operation
B32, B8 = X.bits_type(32), X.bits_type(8)
MEM = X.memory_effect_type()
PROC = X.effect_type(X.EffectDomain.SYSCALL, 0)
ABI = b"wasm32-import"
legacy = lambda extra: X.wasm32_web_target() if False else None

def legacy_target(extra):
    for name in ("wasm32_test_target", "wasm32_target", "wasm32_legacy_target", "wasm32_core_target"):
        f = getattr(X, name, None)
        if f:
            return f
    return None

def two_entry(target):
    g = GraphBuilder(); b = g.block()
    b.ret(b.const(B32, 1), b.const(B32, 2))
    entry = g.function((), (B32, B32))
    return entry, (*g.objects.values(), B32), target

def foreign(outputs, target, args=(B32,), library=b"env", name=b"pair", use=True):
    decl = X.foreign_function_symbol(library, name, args, outputs, abi=ABI)
    g = GraphBuilder(); b = g.block(PROC)
    (proc,) = b.params
    values = []
    ins = [b.const(B32, 3)]
    if PROC in args:
        ins.append(proc)
    result = b.op(O.CALL_FOREIGN, tuple(ins), outputs, entity=decl)
    if PROC in outputs:
        proc = result[list(outputs).index(PROC)]
    b.ret(proc)
    entry = g.function((PROC,), (PROC,))
    return entry, (*g.objects.values(), B32, PROC, MEM, decl), target

def show(compilers, name, built):
    entry, objects, target = built
    try:
        reader = program_store(entry, target, objects)
    except X.XaxError as e:
        return print(name, "reference verify:", e.diagnostic)
    path = "ab/%s.xax" % name
    snapshot(reader, entry, target, path)
    for c in compilers:
        rc, out = native(c, path)
        print(name, c.split("/")[-2], rc, out if rc == 1 else (len(out) if rc == 0 else out))

def legacy_with(extra=()):
    base = X.wasm32_target()
    identity = b"wasm32-core-module-v1"
    operations = (1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, *extra)
    body = bytearray(X.uleb(len(identity)) + identity)
    for value in (1, 2, 2, 2, 64, 32):
        body.extend(X.uleb(value))
    body.extend(X.uleb(len(operations)) + bytes(operations))
    body.extend(X.uleb(4) + bytes((1, 2, 3, 4)))
    return X.SemanticObject.create(X.Kind.TARGET, bytes(body))

if __name__ == "__main__":
    cs = sys.argv[1:]
    show(cs, "entry-wasi", two_entry(wasi_target()))
    show(cs, "entry-legacy", two_entry(legacy_with()))
    show(cs, "f2-wasi", foreign((B32, B32), wasi_target()))
    show(cs, "f2m-wasi", foreign((B32, MEM, B32, PROC), wasi_target(), args=(B32, PROC)))
    show(cs, "f2-browser", foreign((B32, B32, PROC), X.wasm32_browser_target(), args=(B32, PROC), library=b"xax-web-v1", name=b"two"))
    show(cs, "f2-legacy", foreign((B32, B32), legacy_with((42,))))
    show(cs, "f1-wasi", foreign((B32,), wasi_target()))
    show(cs, "f1p-wasi", foreign((B32, MEM, PROC), wasi_target(), args=(B32, PROC)))
    show(cs, "f1-legacy", foreign((B32,), legacy_with((42,))))

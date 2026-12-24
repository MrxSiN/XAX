import sys
sys.path.insert(0, "/tmp/claude-0/s/814335570761/scratchpad/k-wasm")
sys.path.insert(0, "/home/user/wt/wasm-workload/compiler/tests")
from h import *
from test_xax_recursion import factorial_group, parity_group, program, wasm32_general_target
from xax_wasm import compile_wasm
B32 = X.bits_type(32)
t = wasm32_general_target()
for name, (reader, entry) in (("fact", program(factorial_group(), 0, t)), ("even", program(parity_group()[0], parity_group()[1], t)),
                              ("odd", program(parity_group()[0], parity_group()[2], t))):
    im = compile_wasm(reader, entry.cid, t.cid); ref = getattr(im, "module", None) or getattr(im, "code", None) or getattr(im, "data", None)
    snapshot(reader, entry, t, "mv/p8.xax")
    st, out = native(sys.argv[1], "mv/p8.xax")
    print(name, st, len(out) if st == 0 else out, len(ref), st == 0 and out == ref)

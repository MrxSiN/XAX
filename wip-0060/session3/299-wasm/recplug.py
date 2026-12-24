# scratch pytest plugin: record every wasm32-import declaration the tests construct
import os, atexit, sys
import xax_compiler as X
_orig = X.foreign_function_symbol
def record(library, name, inputs, outputs, *a, **k):
    if k.get("abi") == b"wasm32-import":
        n = sum(1 for t in outputs if not X._is_proof_type(t))
        with open(os.environ["REC"], "a") as f:
            f.write("%d %s %s\n" % (n, library.decode(), name.decode()))
    return _orig(library, name, inputs, outputs, *a, **k)
X.foreign_function_symbol = record

# scratch harness (input construction only)
import sys, os, subprocess, json
W = "/home/user/wt/wasm-workload/compiler"
sys.path[:0] = [W + "/src", W + "/reference", W + "/tests", W]; sys.dont_write_bytecode = True
import xax_compiler as X
from xax_graph_builder import GraphBuilder, program_store
from xax_platform import wasi_preview1_api
S = "/tmp/claude-0/s/814335570761/scratchpad"
SEED = "/home/user/XAX/compiler/bootstrap/seed/xaxc-linux-x86_64"
EXTRA = (X.Operation.CALL_FOREIGN, X.Operation.POINTER_ADDRESS, X.Operation.POINTER_REBASE, X.Operation.LINK_MAKE, X.Operation.LINK_FOLLOW, X.Operation.LINK_TARGET,
         X.Operation.BIT_XOR, X.Operation.BIT_AND, X.Operation.BIT_OR, X.Operation.UDIV, X.Operation.UREM, X.Operation.INT_TRUNCATE, X.Operation.INT_ZERO_EXTEND, X.Operation.HEAP_VIEW, X.Operation.ROTATE_RIGHT)
def wasi_target(extra=EXTRA): return X.wasm32_general_target(X.WASM32_WASI_IDENTITY, extra)
def plain_target(extra=EXTRA): return X.wasm32_general_target(b"wasm32-core-module-v2", extra)
def snapshot(reader, entry, target, path):
    from test_xax_selfhost_general_build import _program
    objects = tuple(i for i in reader.objects() if i.kind not in (X.Kind.MODULE, X.Kind.PROGRAM_ROOT) and i.cid != target.cid)
    p = _program(objects, {b"image": entry}, target)
    open(path, "wb").write(p.data)
def native(c, path):
    out = path + ".wasm"
    r = subprocess.run([c, "build", path, out, path + ".prov"], capture_output=True, timeout=600)
    if r.returncode == 1:
        data = open(out, "rb").read()
        from xax_selfhost_diagnostics import decode_record
        return 1, decode_record([int.from_bytes(data[k:k+8], "little") for k in range(0, len(data), 8)])
    return r.returncode, (open(out, "rb").read() if r.returncode == 0 else r.stderr)
RUN = '''
const fs=require("fs");const {WASI}=require("node:wasi");
const bytes=fs.readFileSync(process.argv[1]);
if(!WebAssembly.validate(bytes)){console.error("INVALID");process.exit(99)}
const wasi=new WASI({version:"preview1",args:["p"],env:{},returnOnExit:true});
const i=new WebAssembly.Instance(new WebAssembly.Module(bytes),wasi.getImportObject());
process.exitCode=wasi.start(i);
'''
def run_wasi(path, stdin=b""):
    return subprocess.run(["node", "--no-warnings", "-e", RUN, path], input=stdin, capture_output=True, timeout=600)

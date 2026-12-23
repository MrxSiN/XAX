# render.py <store> <outdir>: every function's view (F<n>.v), byte-identical form to `xaxc edit <store> F<n>`
import sys, os, time
W = "/home/user/wt/resource-bounds/compiler"
sys.path[:0] = [W + "/src", W + "/reference", W + "/tests", W]
sys.dont_write_bytecode = True
import xax_compiler as X
import test_xax_selfhost_edit as T
data = open(sys.argv[1], "rb").read()
t = time.time()
reader = X.StoreReader(data)
fs = T.ws_functions(reader)
T.ws_functions = lambda r: fs
os.makedirs(sys.argv[2], exist_ok=True)
for n in range(len(fs)):
    open(f"{sys.argv[2]}/F{n}.v", "w").write(T.ws_view(reader, n))
print(len(fs), time.time() - t, flush=True)

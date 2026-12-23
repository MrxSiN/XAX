import sys
from xax_compiler import StoreReader, verify_store, XaxError, Kind
r = StoreReader(open(sys.argv[1], "rb").read())
try:
    verify_store(r); print("OK")
except Exception as e:
    d = getattr(e, "diagnostic", e); print(d); import traceback; fr = traceback.extract_tb(e.__traceback__); print([f.name for f in fr][-6:])
    import inspect
    tb = e.__traceback__
    while tb:
        l = tb.tb_frame.f_locals
        for k in ("function", "graph", "node", "block_index", "node_index"):
            if k in l: print(tb.tb_frame.f_code.co_name, k, str(l[k])[:200])
        tb = tb.tb_next

exec(open("/tmp/claude-0/s/814335570761/scratchpad/k-wasm/hv.py").read().split("for offset in")[0])
for offset in (0, 4):
    f, objs = prog(offset)
    reader = program_store(f, wasi_target(), objs)
    from xax_compiler import _parse_graph
    o = {c.cid: c for c in reader.objects()}
    graph = next(c for c in f.references if o[c].kind == X.Kind.GRAPH_FRAGMENT)
    pg = _parse_graph(o[graph], o.__getitem__)
    print(offset, [(r.tag, r.block, r.index, e) for r, e in pg.pointer_extents])

# scratch: build small fixture stores with arbitrary operation numbers (Python used only to construct test input)
import sys
sys.path[:0]=['/home/user/wt/checked-arithmetic/compiler/src','/home/user/wt/checked-arithmetic/compiler/reference','/home/user/wt/checked-arithmetic/compiler']
from xax_compiler import *
import xax_compiler as X
from xax_graph_builder import GraphBuilder, program_store
B = {w: bits_type(w) for w in (1,8,16,32,64,7,33)}
def target_with(ops):
    t = x86_64_windows_pe_target()
    return t
def store(entry, objects, target):
    module = object_with_refs(Kind.MODULE, (entry, target))
    root = object_with_refs(Kind.PROGRAM_ROOT, (module,))
    available = {o.cid:o for o in (*objects, entry, target, module, root)}
    reach={}; p=[root.cid]
    while p:
        c=p.pop()
        if c not in reach: reach[c]=available[c]; p.extend(reach[c].references)
    return write_store(root.cid, tuple(reach.values()))
def binop(op, w, attrs=()):
    g=GraphBuilder(); b=g.block(B[w],B[w])
    r=b.op1(op,(b.params[0],b.params[1]),B[w], attributes=attrs)
    b.ret(r)
    f=g.function((B[w],B[w]),(B[w],))
    return f, g.objects.values()

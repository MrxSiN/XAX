import sys
sys.path.insert(0,sys.argv[1])
import xax_compiler as C, xax_inline, xax_prefetch
r=C.StoreReader(open(sys.argv[2],'rb').read())
OPN={o.value:o.name.lower() for o in C.Operation}
def v(x): return ('b%d.p%d'%(x.block,x.index)) if x.tag==0 else 'n%d.%d'%(x.block,x.index)+('.r%d'%x.result if x.result else '')
for o in r.objects():
    if o.kind!=C.Kind.FUNCTION: continue
    try: g=C.parse_function_graph(o,r.get)
    except Exception: continue
    view=xax_inline.inline_leaf_calls(g,r.get)
    view,marks=xax_prefetch.prefetch_next_iteration(view,r.get)
    if len(sys.argv)>3 and not marks: continue
    print(o.cid.hex()[:12],len(view.blocks),'entry',view.entry,{v(k):[(v(a),s) for a,s in m] for k,m in marks.items()})
    for bi,b in enumerate(view.blocks):
        t=b.terminator
        print(' B%d(%d):'%(bi,len(b.parameters)), ' '.join(OPN[int(n.operation)][:6] for n in b.nodes), '|', t.kind.name, [v(x) for x in t.values], [(tg,[v(a) for a in args]) for tg,args in t.edges])

import sys, xax_compiler as X
r=X.StoreReader(open(sys.argv[1],'rb').read(), verify_digest=False)
old=X.StoreReader(open(sys.argv[2],'rb').read(), verify_digest=False)
oc={o.cid for o in old.objects()}
objs={o.cid:o for o in r.objects()}
def res(c): return objs[c]
new=[o for c,o in objs.items() if c not in oc and o.kind==X.Kind.FUNCTION]
for f in new:
    try:
        g=X.parse_function_graph(f,res)
    except Exception as e:
        print('parse', str(e)[:300]); continue
    for bi,b in enumerate(g.blocks):
        for ni,n in enumerate(b.nodes):
            if n.operation==5:
                _,p,rr=X._decode_function_interface(n.entity,res)
                if n.operand_types!=p or n.results!=rr:
                    print(f.cid.hex()[:12],'block',bi,'node',ni,'callee',n.entity.cid.hex()[:16],len(n.operand_types),len(p),len(n.results),len(rr))
print('---')
for f in new:
    try: X.parse_function_graph(f,res)
    except X.XaxError as e: print(f.cid.hex(), e.diagnostic if hasattr(e,'diagnostic') else e.__dict__)

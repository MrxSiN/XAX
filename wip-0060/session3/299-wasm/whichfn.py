import sys, xax_compiler as X
rec=open(sys.argv[1],'rb').read(); cid=rec[48:80]
r=X.StoreReader(open(sys.argv[2],'rb').read(), verify_digest=False)
L={p[1]:p[0] for p in (l.split() for l in open(sys.argv[3]).read().split('\n')[1:]) if len(p)>1}
objs={o.cid:o for o in r.objects()}
o=objs.get(cid); print('subject', o.kind if o else None)
for c,o2 in objs.items():
    if cid in o2.references:
        print(' ref by', o2.kind.name, c.hex()[:16], L.get(c.hex()))
        for c3,o3 in objs.items():
            if c in o3.references and o3.kind==X.Kind.FUNCTION: print('   fn', c3.hex()[:16], L.get(c3.hex()))

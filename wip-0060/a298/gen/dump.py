import sys,re,pickle
sys.path[:0]=['/home/user/wt/chain-walk/compiler/reference','/home/user/wt/chain-walk/compiler/src']
import xax_compiler as C
store,view,out=sys.argv[1:4]
r=C.StoreReader(open(store,'rb').read(),verify_digest=False)
cids={}
for l in open(view).read().split('\n')[1:]:
    p=l.split()
    if p: cids[bytes.fromhex(p[1])]=int(p[0][1:])
def name(e):
    if e is None: return ''
    if e.cid in cids: return 'F%d'%cids[e.cid]
    return e.cid.hex()[:12]
OPN={o.value:o.name.lower() for o in C.Operation}
res={}
def vr(v):
    if v.tag==0: return 'b%d.p%d'%(v.block,v.index)
    return 'b%d.n%d'%(v.block,v.index)+('.r%d'%v.result if v.result else '')
for cid,n in sorted(cids.items(),key=lambda x:x[1]):
    fn=r.get(cid)
    try: g=C.parse_function_graph(fn,r.get)
    except Exception as e: res[n]='F%d group/err %s\n'%(n,e); continue
    L=['F%d %s blocks=%d entry=%d'%(n,cid.hex()[:16],len(g.blocks),g.entry)]
    # parameter names as numbered by the view
    P={};N={};pi=0;ni=0
    for bi,b in enumerate(g.blocks):
        for k in range(len(b.parameters)): P[(bi,k)]=pi; pi+=1
        for k in range(len(b.nodes)): N[(bi,k)]=ni; ni+=1
    def v(x):
        if x.tag==0: return 'P%d'%P[(x.block,x.index)]
        return 'N%d'%N[(x.block,x.index)]+('.R%d'%x.result if x.result else '')
    for bi,b in enumerate(g.blocks):
        L.append('B%d(%s)'%(bi,','.join('P%d'%P[(bi,k)] for k in range(len(b.parameters)))))
        for k,nd in enumerate(b.nodes):
            ent=''
            if nd.operation==C.Operation.CONSTANT:
                try: ent=str(C._decode_constant(nd.entity,r.get)[1])
                except Exception: ent=name(nd.entity)
            elif nd.entity is not None: ent='entity='+name(nd.entity)
            L.append('N%d %s %s %s%s'%(N[(bi,k)],OPN.get(int(nd.operation),nd.operation),ent,' '.join(v(x) for x in nd.operands),' %s'%list(nd.attributes) if nd.attributes else ''))
        t=b.terminator
        L.append('%s %s %s'%(t.kind.name.lower(),' '.join(v(x) for x in t.values),' '.join('B%d(%s)'%(tg,','.join(v(a) for a in args)) for tg,args in t.edges)))
    res[n]='\n'.join(L)+'\n'
pickle.dump(res,open(out,'wb'))

# scratch: dump every function of a store in xaxc's view format (for reading only)
import sys
sys.path[:0]=['/home/user/wt/checked-arithmetic/compiler/src','/home/user/wt/checked-arithmetic/compiler/reference','/home/user/wt/checked-arithmetic/compiler']
from xax_compiler import *
import xax_compiler as X
store, listing, out = sys.argv[1], sys.argv[2], sys.argv[3]
r = StoreReader(open(store,'rb').read(), verify_digest=False)
res = store_resolver(r)
fid = {}
for line in open(listing).read().split('\n')[1:]:
    if line.startswith('F'):
        a = line.split()
        fid[bytes.fromhex(a[1])] = a[0]
names = {1:'add.wrap',2:'sub.wrap',3:'mul.wrap',4:'call.group_member',5:'call.direct',6:'constant',38:'checked.load.bits.le',39:'checked.store.bits.le',57:'int.compare',62:'bit.xor',63:'rotate.right',67:'bit.and',68:'bit.or',69:'udiv',70:'urem',71:'int.truncate',72:'int.zero.extend'}
o = open(out,'w')
def term(t,val):
    k=int(t.kind)
    E=lambda e:'B%d(%s)'%(e[0], ','.join(val(v) for v in e[1]))
    if k==1: return 'br '+E(t.edges[0])
    if k==2: return 'cbr %s %s %s'%(val(t.values[0]), E(t.edges[0]), E(t.edges[1]))
    if k==3: return 'ret '+' '.join(val(v) for v in t.values)
    return 'trap '+t.payload.hex()
for cid, h in sorted(fid.items(), key=lambda kv:int(kv[1][1:])):
    try:
        g = parse_function_graph(res(cid), res)
        types = []
        def T(c):
            if c not in types: types.append(c)
            return 'T%d'%types.index(c)
        _go, params, rets = X._decode_function_interface(res(cid), res)
        sig = '(%s)->(%s)'%(','.join(T(c) for c in params), ','.join(T(c) for c in rets))
        pn = {}; nn = {}
        p=n=0
        for bi,b in enumerate(g.blocks):
            for pi,_ in enumerate(b.parameters): pn[(bi,pi)]=p; p+=1
            for ni,_ in enumerate(b.nodes): nn[(bi,ni)]=n; n+=1
        def V(v):
            v_ = v
            if hasattr(v_,'kind'):
                pass
            tag = getattr(v_,'tag',None)
            return v_
        def val(v):
            if v.tag == 0: return 'P%d'%pn[(v.block, v.index)]
            s='N%d'%nn[(v.block, v.index)]
            return s+('.R%d'%v.result if v.result else '')
        lines=[]
        n=0
        for bi,b in enumerate(g.blocks):
            lines.append('B%d(%s)'%(bi, ','.join('P%d:%s'%(pn[(bi,pi)],T(c)) for pi,c in enumerate(b.parameters))))
            for ni,node in enumerate(b.nodes):
                nm = names.get(int(node.operation)) or Operation(node.operation).name.lower().replace('_','.')
                parts=['N%d'%n, nm]
                if node.operation==Operation.CONSTANT:
                    c = node.entity
                    try:
                        body=c.body; refs=c.references
                        parts.append('CONST:'+body.hex()[-16:])
                    except Exception as e: parts.append(c.cid.hex())
                elif node.entity is not None:
                    parts.append('entity=%s'%fid.get(node.entity.cid, node.entity.cid.hex()))
                if node.member is not None: parts.append('member=%d'%node.member)
                parts += [val(v) for v in node.operands]
                s=' '.join(parts)
                if node.results: s+=' -> '+','.join(T(c) for c in node.results)
                if node.attributes: s+=' [%s]'%','.join(map(str,node.attributes))
                lines.append(s); n+=1
            t=b.terminator
            lines.append(term(t,val))
        o.write('=== %s %s\n%s\n'%(h,cid.hex(),sig))
        o.write('\n'.join(lines)+'\n')
        for i,c in enumerate(types):
            ob=res(c)
            o.write('T%d kind%d %s %s\n'%(i, ob.kind, ob.body.hex()[:80], c.hex()[:12]))
    except Exception as e:
        o.write('=== %s %s ERR %r\n'%(h,cid.hex(),e))

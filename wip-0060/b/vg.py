# scratch: parse a function view, add/replace blocks, print a `define` body (renumbered)
import re
class Fn:
    def __init__(s,path):
        L=open(path).read().replace('\r','').split('\n')
        s.sig=L[2]; s.blocks={}; s.order=[]; s.types=[]; cur=None
        for l in L[3:]:
            m=re.match(r'(B\d+)\((.*)\)$',l)
            if m: cur=m[1]; s.order.append(cur); s.blocks[cur]=[ [p.split(':') for p in m[2].split(',')], [], None]; continue
            if re.match(r'T\d+ ',l): s.types.append(l); continue
            if re.match(r'(br|cbr|ret|trap)\b',l): s.blocks[cur][2]=l; continue
            if l.strip(): s.blocks[cur][1].append(l)
        s.n=0
    def add(s,name,like,extra=()):
        ps=[[f'{name}_p{i}',t] for i,(_,t) in enumerate(s.blocks[like][0])]+[[f'{name}_x{i}',t] for i,t in enumerate(extra)]
        s.order.append(name); s.blocks[name]=[ps,[],None]; return [p[0] for p in ps]
    def text(s,name):
        cids=s.cids
        pm={};nm={};bm={b:f'B{i}' for i,b in enumerate(s.order)}
        for b in s.order:
            for p,_ in s.blocks[b][0]: pm[p]=f'P{len(pm)}'
            for l in s.blocks[b][1]: nm[l.split(' ',1)[0]]=f'N{len(nm)}'
        al={**pm,**nm,**bm}
        def r(l):
            def f(m):
                w=m[0]; return al.get(w,w)
            l=re.sub(r'(?<![=\w])[A-Za-z][A-Za-z0-9_]*',f,l)
            return re.sub(r'entity=(F\d+)',lambda m:'entity='+cids[m[1]],l)
        o=[f'define @{name}',s.sig]
        for b in s.order:
            ps,ns,t=s.blocks[b]
            o.append(bm[b]+'('+','.join(f'{pm[p]}:{ty}' for p,ty in ps)+')'); o+=[r(x) for x in ns]; o.append(r(t))
        return '\n'.join(o+s.types+['end'])+'\n'
class Bld:
    """writes nodes into one new block"""
    def __init__(s,f,name,emitfn,U='T9',tys=('T3','T5','T2')):
        s.f=f;s.name=name;s.ns=f.blocks[name][1];s.k=0;s.emitfn=emitfn;s.U=U;s.tys=tys
    def node(s,txt):
        s.k+=1;n=f'n{s.name}_{s.k}'; s.ns.append(f'{n} {txt}'); return n
    def c(s,v,t=None): return s.node(f'constant {v} -> {t or s.U}')
    def v(s,x): return s.c(x) if isinstance(x,int) else x
    def op(s,o,a,b): return s.node(f'{o} {s.v(a)} {s.v(b)} -> {s.U}')
    def cmp(s,code,a,b): return s.node(f'int.compare {s.v(a)} {s.v(b)} -> T10 [{code}]')
    def z(s,x): return s.node(f'int.zero.extend {x} -> {s.U}')
    def load8(s,ptr,off,mem):
        n=s.node(f'checked.load.bits.le {ptr} {s.v(off)} {mem} -> T11,T2 [1,1]'); return s.z(n),n+'.R1'
    def load32(s,ptr,off,mem):
        n=s.node(f'checked.load.bits.le {ptr} {s.v(off)} {mem} -> {s.U},T2 [4,1]'); return n,n+'.R1'
    def absneg(s,x):  # unsigned byte x -> |signed x|, neg flag
        neg=s.z(s.cmp(5,x,127)); t=s.op('sub.wrap',256,s.op('add.wrap',x,x)); return s.op('add.wrap',x,s.op('mul.wrap',neg,t)),neg
    def emit(s,vals):
        ptr,view,mem,pos=s.st
        for v in vals:
            n=s.node(f'call.direct entity={s.emitfn} {ptr} {view} {mem} {pos} {s.v(v)} -> {s.U},{",".join(s.tys)}')
            ptr,view,mem,pos=n+'.R1',n+'.R2',n+'.R3',n
        s.st=(ptr,view,mem,pos)

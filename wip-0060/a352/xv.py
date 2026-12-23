# scratch: tiny structured emitter for native batch `define` blocks (XAX view syntax).
# Every non-entry block takes every declared variable as a parameter.
TYPES={'u64':'bits64','u1':'bits1',
 'pd':'form2 31d89717f6b958bf0f6b6a810c2ae04d1a72385c46caaff6dedb6f56143ed1bd',
 'vd':'form4 1feb03b93fc61d17ff1f0f91be900ab4b6f7c3fb8c2f1c5dbc33fa7f9b16276f',
 'mem':'form3 2b2704e5644b2a600cc1c05f91f133f54c03637cddb3aaf658a635fff068bd0a',
 'pg':'form2 714382dabf692e7d84efff2336af149c8e48fca9dac5961c76235307d841b577',
 'vg':'form4 bffa9d94d4de47470abed5cb4eb41ee05504ef391a9899dd6eb93d67335d82bd'}

class Fn:
    def __init__(s,name,params,rets,locals_=()):
        s.name=name; s.params=list(params); s.rets=list(rets)
        s.vars=list(params)+list(locals_)      # (name,type)
        s.blocks=[]; s.cur=None
        s.block('entry')
    def block(s,label):
        s.cur={'label':label,'nodes':[],'term':None,'env':{}}
        if label=='entry': s.cur['env']={n:('P',label,n) for n,_ in s.params}
        else: s.cur['env']={n:('P',label,n) for n,_ in s.vars}
        s.blocks.append(s.cur)
    def node(s,op,args,types,attrs=None,extra=''):
        n={'op':op,'extra':extra,'args':list(args),'types':types,'attrs':attrs}
        s.cur['nodes'].append(n); return ('N',n,0)
    def v(s,x):
        if isinstance(x,int): return s.node('constant',[],['u64'],extra=str(x))
        if isinstance(x,str): return s.cur['env'][x]
        return x
    def set(s,name,x): s.cur['env'][name]=s.v(x)
    def bin(s,op,a,b): a=s.v(a); b=s.v(b); return s.node(op,[a,b],['u64'])
    def add(s,a,b): return s.bin('add.wrap',a,b)
    def sub(s,a,b): return s.bin('sub.wrap',a,b)
    def mul(s,a,b): return s.bin('mul.wrap',a,b)
    def udiv(s,a,b): return s.bin('udiv',a,b)
    def band(s,a,b): return s.bin('bit.and',a,b)
    def bor(s,a,b): return s.bin('bit.or',a,b)
    def cmp(s,a,b,k): a=s.v(a); b=s.v(b); return s.node('int.compare',[a,b],['u1'],attrs=[k])
    def z(s,bit): return s.node('int.zero.extend',[bit],['u64'])
    def eq(s,a,b): return s.z(s.cmp(a,b,1))
    def ne(s,a,b): return s.z(s.cmp(a,b,2))
    def lt(s,a,b): return s.z(s.cmp(a,b,3))
    def nz(s,x): return s.cmp(x,0,2)
    MAX={'d':268435455,'g':1073741823}
    def off(s,space,i):
        m=s.MAX[space]; i=s.v(i)
        c=s.lt(i,m+1); r=s.add(m,s.mul(c,s.sub(i,m)))
        return s.mul(r,8)
    def load(s,space,i):
        o=s.off(space,i)
        n=s.node('checked.load.bits.le',[s.v(space),o,s.v(space+'m')],['u64','mem'],attrs=[8,1])
        s.cur['env'][space+'m']=('N',n[1],1); return n
    def store(s,space,i,val):
        o=s.off(space,i); val=s.v(val)
        n=s.node('checked.store.bits.le',[s.v(space),o,val,s.v(space+'m')],['mem'],attrs=[8,1])
        s.cur['env'][space+'m']=n
    def call(s,entity,args,types):
        n=s.node('call.direct',[s.v(a) for a in args],types,extra='entity='+entity)
        return [('N',n[1],i) for i in range(len(types))]
    def args(s,label):
        return [s.cur['env'][n] for n,_ in s.vars]
    def br(s,label): s.cur['term']=('br',[(label,s.args(label))])
    def cbr(s,cond,a,b): s.cur['term']=('cbr',cond,[(a,s.args(a)),(b,s.args(b))])
    def ret(s,*vals): s.cur['term']=('ret',[s.v(x) for x in vals])
    def emit(s):
        bi={b['label']:i for i,b in enumerate(s.blocks)}
        pnum={}; p=0
        for b in s.blocks:
            names=[n for n,_ in (s.params if b['label']=='entry' else s.vars)]
            for n in names: pnum[(b['label'],n)]=p; p+=1
        nnum={}; k=0
        for b in s.blocks:
            for n in b['nodes']: nnum[id(n)]=k; k+=1
        order=[]
        def t(ty):
            if ty not in order: order.append(ty)
            return 'T%d'%order.index(ty)
        sig='(%s)->(%s)'%(','.join(t(ty) for _,ty in s.params),','.join(t(ty) for ty in s.rets))
        def val(x):
            if x[0]=='P': return 'P%d'%pnum[(x[1],x[2])]
            r='N%d'%nnum[id(x[1])]
            return r+('.R%d'%x[2] if x[2] else '')
        out=['define @'+s.name,sig]
        for i,b in enumerate(s.blocks):
            ps=s.params if b['label']=='entry' else s.vars
            out.append('B%d(%s)'%(i,','.join('P%d:%s'%(pnum[(b['label'],n)],t(ty)) for n,ty in ps)))
            for n in b['nodes']:
                parts=['N%d'%nnum[id(n)],n['op']]
                if n['extra']: parts.append(n['extra'])
                parts+= [val(a) for a in n['args']]
                parts.append('-> '+','.join(t(y) for y in n['types']))
                if n['attrs'] is not None: parts.append('[%s]'%','.join(map(str,n['attrs'])))
                out.append(' '.join(parts))
            tm=b['term']; assert tm, b['label']
            def edge(e): return 'B%d(%s)'%(bi[e[0]],','.join(val(a) for a in e[1]))
            if tm[0]=='br': out.append('br '+edge(tm[1][0]))
            elif tm[0]=='cbr': out.append('cbr %s %s %s'%(val(tm[1]),edge(tm[2][0]),edge(tm[2][1])))
            else: out.append('ret '+' '.join(val(a) for a in tm[1]))
        out+=['T%d %s'%(i,TYPES[ty]) for i,ty in enumerate(order)]
        out.append('end')
        return '\n'.join(out)+'\n'

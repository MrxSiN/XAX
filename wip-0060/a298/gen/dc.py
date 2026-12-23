import pickle,re,sys
d=pickle.load(open('driver.pkl','rb'))
NAMES={}
try:
    for l in open('gen/names.txt'):
        a,b=l.split(); NAMES[a]=b
except Exception: pass
G=['G_VEXT','G_VTYPE','G_VPROD','G_VREAD','G_VMULTI','G_VFWD','G_VPARAM','G_VSTAMP','G_VPOS','G_VCOUNT','G_STAMP','G_BLIST','G_BCOUNT','G_BENTRY','G_GEXT','G_CIDX','G_CAND','G_FKEYS','G_FKEYN','G_LIFT_ENTRY','G_VIEW_OUT','G_VSTAMP2','G_MORE','G_AUDIT']
GBASE=29360128
def parse(t):
    L=t.rstrip('\n').split('\n')
    blocks=[]
    for l in L[1:]:
        m=re.match(r'B(\d+)\((.*)\)$',l)
        if m:
            blocks.append({'params':m.group(2).split(',') if m.group(2) else [],'nodes':[],'term':None}); continue
        m=re.match(r'(N\d+) (\S+) ?(.*)$',l)
        if m:
            args=m.group(3); attr=None
            a=re.search(r' \[([0-9, ]+)\]$',' '+args)
            if a: attr=a.group(1); args=(' '+args)[:a.start()].strip()
            blocks[-1]['nodes'].append((m.group(1),m.group(2),args.split(),attr)); continue
        parts=l.split(' ')
        kind=parts[0]; vals=[]; edges=[]
        for p in parts[1:]:
            e=re.match(r'B(\d+)\((.*)\)$',p)
            if e: edges.append((int(e.group(1)),e.group(2).split(',') if e.group(2) else []))
            elif p: vals.append(p)
        blocks[-1]['term']=(kind,vals,edges)
    return L[0],blocks
def dc(n):
    head,blocks=parse(d[n])
    preds={}
    for bi,b in enumerate(blocks):
        for t,args in b['term'][2]: preds.setdefault(t,[]).append((bi,args))
    sub={}
    def res(x):
        while x in sub: x=sub[x]
        return x
    ch=True
    while ch:
        ch=False
        for bi,b in enumerate(blocks):
            if bi==0: continue
            for k,p in enumerate(b['params']):
                if p in sub: continue
                vals={res(args[k]) for _,args in preds.get(bi,[])}-{p}
                if len(vals)==1: sub[p]=vals.pop(); ch=True
    defs={}
    for b in blocks:
        for nd in b['nodes']: defs[nd[0]]=nd
    def const(x):
        x=res(x); d_=defs.get(x)
        return int(d_[2][0]) if d_ and d_[1]=='constant' else None
    def addr(x):
        x=res(x); d_=defs.get(x)
        if not d_ or d_[1]!='bit_or' or res(d_[2][0])!=res(d_[2][1]): return None
        m=defs.get(res(d_[2][0]))
        if not m or m[1]!='mul_wrap' or const(m[2][1])!=8: return None
        z=res(m[2][0]); a=defs.get(z)
        if a and a[1]=='add_wrap':
            mm=defs.get(res(a[2][1]))
            if mm and mm[1]=='mul_wrap':
                sb=defs.get(res(mm[2][1]))
                if sb and sb[1]=='sub_wrap': return res(sb[2][0])
        return None
    used={}
    def mark(x):
        x=res(x)
        if x.startswith('P') or '.R' in x: x0=x.split('.')[0]
        else: x0=x
        used[x0]=used.get(x0,0)+1
    OPS={'add_wrap':'+','sub_wrap':'-','mul_wrap':'*','udiv':'/','urem':'%','bit_and':'&','bit_or':'|','bit_xor':'^'}
    CMP={'0':'?0','1':'==','2':'!=','3':'<','4':'<=','5':'>','6':'>=','7':'?7'}
    CMP={'1':'==','2':'!=','3':'<u','4':'<=u','5':'>u','6':'>=u'}
    def ex(x,depth=0):
        x=res(x)
        c=const(x)
        if c is not None:
            if GBASE<=c<GBASE+64:
                s=c-GBASE
                if 36<=s<36+len(G): return G[s-36]+'@'
                return 'GLOB+%d'%s
            return str(c)
        d_=defs.get(x)
        if d_ is None: return x
        nm,op,args,attr=d_
        a=addr(x)
        if a is not None: return ex(a,depth)
        if depth>6: return nm
        if op in OPS: return '(%s %s %s)'%(ex(args[0],depth+1),OPS[op],ex(args[1],depth+1))
        if op=='int_compare': return '(%s %s %s)'%(ex(args[0],depth+1),CMP.get(attr,attr),ex(args[1],depth+1))
        if op=='int_zero_extend' or op=='int_truncate': return ex(args[0],depth)
        return nm
    out=[head]
    for bi,b in enumerate(blocks):
        ps=[p for p in b['params'] if p not in sub]
        out.append('B%d(%s)  <- %s'%(bi,','.join(ps),','.join('B%d'%p for p,_ in preds.get(bi,[]))))
        for nm,op,args,attr in b['nodes']:
            if op=='constant' or op in OPS or op in ('int_compare','int_zero_extend','int_truncate'): continue
            if op=='checked_load_bits_le' or op=='load_bits_le':
                out.append('   %s = [%s]'%(nm,ex(args[1]) if op=='checked_load_bits_le' else ex(args[0])))
            elif op=='checked_store_bits_le' or op=='store_bits_le':
                out.append('   [%s] = %s'%(ex(args[1]) if op=='checked_store_bits_le' else ex(args[0]), ex(args[2] if op=='checked_store_bits_le' else args[1])))
            elif op=='call_direct':
                f=args[0].split('=')[1]; rest=[a for a in args[1:]]
                out.append('   %s = %s(%s)'%(nm,NAMES.get(f,f),', '.join(ex(a) for a in rest if not res(a).startswith('P') or True)))
            else: out.append('   %s = %s %s'%(nm,op,' '.join(ex(a) for a in args)))
        kind,vals,edges=b['term']
        def es(t,args):
            tps=blocks[t]['params']
            return 'B%d{%s}'%(t,', '.join('%s=%s'%(p,ex(a)) for p,a in zip(tps,args) if p not in sub))
        if kind=='return': out.append('   return '+', '.join(ex(v) for v in vals[:1]))
        elif kind=='conditional_branch': out.append('   if %s then %s else %s'%(ex(vals[0]),es(*edges[0]),es(*edges[1])))
        elif kind=='branch': out.append('   goto %s'%es(*edges[0]))
        else: out.append('   '+kind)
    return '\n'.join(out)
if __name__=='__main__':
    for a in sys.argv[1:]: print(dc(int(a)))

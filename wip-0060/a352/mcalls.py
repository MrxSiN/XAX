import re,pickle
exec(open('cfg.py').read())
blocks,order,nodes=load(497)
idom,pred=doms(blocks,order)
calls,sig,consts,nn=pickle.load(open('cg.pkl','rb'))
def chain(b):
    out=[]
    while b!=order[0]:
        d=idom[b]
        t=blocks[d]['term']
        if t.startswith('cbr'):
            c=t.split()[1]
            s=blocks[d]['succ']
            # which side dominates
            side=None
            x=b
            while idom[x]!=d: x=idom[x]
            x=b
            chainset=set()
            while x!=d: chainset.add(x); x=idom[x]
            if len(pred[b])>=0:
                if s[0] in chainset and len(pred[s[0]])==1: side='T'
                elif s[1] in chainset and len(pred[s[1]])==1: side='F'
            if side:
                desc=nodes.get(c,c)
                m=re.match(r'N\d+ int\.compare (\S+) (\S+) -> T\d+ \[(\d+)\]',desc)
                if m:
                    def v(x):
                        n=nodes.get(x,x)
                        mm=re.match(r'N\d+ constant (\S+)',n)
                        if mm: return mm[1]
                        mm=re.match(r'N\d+ checked\.load\S* (\S+) (\S+)',n)
                        if mm: return f'load({mm[1]}@{v(mm[2])})'
                        mm=re.match(r'N\d+ (mul\.wrap|bit\.or|add\.wrap) (\S+) (\S+)',n)
                        if mm: return f'{mm[1][:3]}({v(mm[2])},{v(mm[3])})'
                        mm=re.match(r'N\d+ (\S+) (.*)',n)
                        return n[:40]
                    desc=f'{v(m[1])[:60]} {m[3]} {v(m[2])[:30]}'
                out.append(f'{side}:{desc[:90]}')
        b=d
    return out[::-1]
for b in order:
    for l in blocks[b]['nodes']:
        m=re.match(r'(N\d+) call\.direct entity=F(\d+)',l)
        if m:
            f=int(m[2])
            if nn[f]>50:
                c=chain(b)
                print(b,m[1],'F%d'%f,nn[f],len(c), ' | '.join(c[-4:]))

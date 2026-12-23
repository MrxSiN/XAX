import re,sys,pickle
def load(f):
    L=open(f'views/F{f}.v').read().split('\n')[3:]
    blocks={};order=[];cur=None;nodes={}
    for l in L:
        m=re.match(r'B(\d+)\(',l)
        if m: cur=int(m[1]);blocks[cur]={'nodes':[],'succ':[],'term':None};order.append(cur);continue
        if cur is None: continue
        if re.match(r'N\d+ ',l): blocks[cur]['nodes'].append(l); nodes[l.split()[0]]=l
        elif l.startswith(('br ','cbr ','ret','trap')):
            blocks[cur]['term']=l
            blocks[cur]['succ']=[int(x) for x in re.findall(r'\bB(\d+)\(',l)]
    return blocks,order,nodes
def doms(blocks,order):
    # iterative dominators
    pred={b:[] for b in blocks}
    for b in blocks:
        for s in blocks[b]['succ']: pred[s].append(b)
    # reverse postorder
    seen=set();po=[]
    st=[(order[0],iter(blocks[order[0]]['succ']))];seen.add(order[0])
    while st:
        b,it=st[-1]
        for s in it:
            if s not in seen:
                seen.add(s);st.append((s,iter(blocks[s]['succ'])));break
        else:
            po.append(b);st.pop()
    rpo=po[::-1];num={b:i for i,b in enumerate(rpo)}
    idom={order[0]:order[0]}
    def inter(a,b):
        while a!=b:
            while num[a]>num[b]: a=idom[a]
            while num[b]>num[a]: b=idom[b]
        return a
    ch=True
    while ch:
        ch=False
        for b in rpo[1:]:
            ps=[p for p in pred[b] if p in idom]
            n=ps[0]
            for p in ps[1:]: n=inter(p,n)
            if idom.get(b)!=n: idom[b]=n;ch=True
    return idom,pred

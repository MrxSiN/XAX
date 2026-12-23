import os,re,pickle
calls={};sig={};consts={};nodes={}
for i in range(1106):
    L=open(f'views/F{i}.v').read().split('\n')
    sig[i]=L[2]
    c=[];k=set();n=0
    for l in L:
        m=re.match(r'N\d+ (\S+) (.*)',l)
        if m:
            n+=1
            if m[1].startswith('call'):
                e=re.match(r'entity=F(\d+)',m[2])
                if e: c.append(int(e[1]))
            if m[1]=='constant':
                v=m[2].split()[0]
                k.add(int(v,16) if v.startswith('0x') else int(v))
    calls[i]=c;consts[i]=k;nodes[i]=n
pickle.dump((calls,sig,consts,nodes),open('cg.pkl','wb'))
callers={}
for f,c in calls.items():
    for g in set(c): callers.setdefault(g,[]).append(f)
roots=[f for f in calls if f not in callers]
print('roots',[(f,nodes[f],len(sig[f])) for f in roots][:20])

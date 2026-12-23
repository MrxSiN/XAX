import pickle,sys,re
calls,sig,consts,nodes=pickle.load(open('cg.pkl','rb'))
callers={}
for f,c in calls.items():
    for g in set(c): callers.setdefault(g,[]).append(f)
for a in sys.argv[1:]:
    f=int(a)
    print(f'F{f} nodes={nodes[f]} sig={sig[f][:200]} callers={callers.get(f,[])[:10]}')
    seen=[]
    for c in calls[f]:
        if c not in seen: seen.append(c)
    print('  calls:',[(c,nodes[c]) for c in seen][:60])

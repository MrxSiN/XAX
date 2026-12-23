import pickle,re
c=pickle.load(open('dc.pkl','rb'))
for n,t in c.items():
    L=t.split('\n'); bases=set()
    for l in L:
        m=re.match(r'\s+(N\d+) = \[G_MORE@\]',l)
        if m: bases.add(m.group(1))
        m=re.match(r'\s+\[\((N\d+) \+ (9|10|0)\)\] = (.*)',l)
        if m and m.group(1) in bases: print(n,l.strip()[:160])
        if re.match(r'\s+\[G_MORE@\] = ',l): print(n,'SETS G_MORE',l.strip()[:100])

import re,glob
F={}
for i in range(1154):
    t=open(f'v/F{i}.v').read()
    F[i]=(t,set(int(x) for x in re.findall(r'\bconstant (\d+)',t)),set(int(x) for x in re.findall(r'entity=F(\d+)',t)))
wa=range(29360320,29360384)
w=[i for i in F if any(c in wa for c in F[i][1])]
print('wasm-global users',len(w))
for i in w:
    t,c,calls=F[i]
    print(i, F[i][0].split('\n')[2][:70], len(t.split('\n')), 'globals', sorted(x-29360320 for x in c if x in wa)[:12], 'calls', sorted(calls)[:30])
callers={}
for i in F:
    for c in F[i][2]: callers.setdefault(c,set()).add(i)
print()
for i in w: print(i,'callers',sorted(callers.get(i,())))

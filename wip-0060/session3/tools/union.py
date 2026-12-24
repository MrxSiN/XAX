# union.py <file>...: resolve add/add conflicts by keeping both sides; in XAX_DECISIONS.md order ADR >= 495 newest first
import re,sys
for p in sys.argv[1:]:
    t=open(p).read()
    if '|||||||' in t: sys.exit('diff3 markers in '+p)
    t=re.sub(r'<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n',lambda m:m[1]+(m[2] if m[2] not in m[1] else ''),t,flags=re.S)
    if p.endswith('XAX_DECISIONS.md'):
        L=t.split('\n'); idx=[i for i,l in enumerate(L) if re.match(r'  - \[ADR-(49[5-9]|5\d\d) ',l)]
        assert idx==list(range(idx[0],idx[0]+len(idx))),idx
        L[idx[0]:idx[-1]+1]=sorted(set(L[idx[0]:idx[-1]+1]),key=lambda l:-int(re.search(r'ADR-(\d+)',l)[1]))
        t='\n'.join(L); parts=re.split(r'(?m)^(?=## )',t)
        num=lambda s:(int(m[1]) if (m:=re.match(r'## ADR-(\d+) ',s)) else 0)
        k=[i for i,s in enumerate(parts) if num(s)>=495]
        assert k==list(range(k[0],k[0]+len(k))),k
        sec=[s.rstrip('\n')+'\n\n' for s in parts[k[0]:k[-1]+1]]; assert len({num(s) for s in sec})==len(sec)
        parts[k[0]:k[-1]+1]=sorted(sec,key=lambda s:-num(s)); t=''.join(parts)
        a=[int(x) for x in re.findall(r'(?m)^## ADR-(\d+) ',t) if int(x)>=495]; c=[int(x) for x in re.findall(r'(?m)^  - \[ADR-(\d+) ',t) if int(x)>=495]
        assert a==c,(a,c); print(p,a)
    assert not re.search(r'(?m)^(<<<<<<<|>>>>>>>)',t); open(p,'w').write(t)

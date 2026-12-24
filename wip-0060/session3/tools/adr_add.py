# adr_add.py <XAX_DECISIONS.md> <section.md>: insert (or replace) an ADR >= 495 section and its Contents line, newest first
import re,sys
p,s=sys.argv[1:]; t=open(p).read(); sec=open(s).read().strip('\n')+'\n\n'
title=re.match(r'## (.*)',sec)[1]; n=int(re.match(r'ADR-(\d+)',title)[1])
slug=re.sub(r'[^\w\- ]','',title.lower()).replace(' ','-')
line=f'  - [{title}](#{slug})'
L=t.split('\n'); num=lambda l:int(m[1]) if (m:=re.match(r'  - \[ADR-(49[5-9]|5\d\d) ',l)) else None
idx=[i for i,l in enumerate(L) if num(l)]; ent={num(L[i]):L[i] for i in idx}; ent[n]=line
L[idx[0]:idx[-1]+1]=[ent[k] for k in sorted(ent,reverse=True)]; t='\n'.join(L)
parts=re.split(r'(?m)^(?=## )',t); hn=lambda s:int(m[1]) if (m:=re.match(r'## ADR-(\d+) ',s)) else 0
k=[i for i,x in enumerate(parts) if hn(x)>=495]; assert k==list(range(k[0],k[0]+len(k)))
d={hn(parts[i]):parts[i].rstrip('\n')+'\n\n' for i in k}; d[n]=sec
parts[k[0]:k[-1]+1]=[d[j] for j in sorted(d,reverse=True)]; open(p,'w').write(''.join(parts)); print(sorted(d,reverse=True))

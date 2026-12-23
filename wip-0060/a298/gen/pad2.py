import re,sys
src=open(sys.argv[1]).read(); k=int(sys.argv[2])
def pad(k):
    o=['define @PAD','(T0)->(T0)','B0(P0:T0)']; prev='P0'
    for j in range(k):
        o.append('N%d add.wrap %s P0 -> T0'%(j,prev)); prev='N%d'%j
    o+=['N%d constant 0 -> T0'%k,'N%d bit.and %s N%d -> T0'%(k+1,prev,k),'ret N%d'%(k+1),'T0 bits64','end']
    return o
lines=src.split('\n')
a=lines.index('define @CHAINS'); b=lines.index('end',a)
body=lines[a:b]
i=next(j for j,l in enumerate(body) if l.startswith('br B1('))
nums=[int(m.group(1)) for l in body[:i] for m in [re.match(r'N(\d+) ',l)] if m]
first=max(nums)+1
rest=[re.sub(r'\bN(\d+)\b',lambda m:'N%d'%(int(m.group(1))+1) if int(m.group(1))>=first else m.group(0),l) for l in body[i:]]
assert ',N20,N21)' in rest[0]
rest[0]=rest[0].replace(',N20,N21)',',N%d,N21)'%first)
lines[a:b]=pad(k)+['define @CHAINS']+body[1:i]+['N%d call.direct entity=@PAD N2 -> T4'%first]+rest
open(sys.argv[3],'w').write('\n'.join(lines))

import re,sys
src=open(sys.argv[1]).read(); k=int(sys.argv[2])
lines=src.split('\n')
a=lines.index('define @CHAINS'); b=lines.index('end',a)
body=lines[a:b]
# insert k pad nodes before the first 'br B1(' ; the pad's result (always 0) replaces the initial index N20
i=next(j for j,l in enumerate(body) if l.startswith('br B1('))
nums=[int(m.group(1)) for l in body[:i] for m in [re.match(r'N(\d+) ',l)] if m]
first=max(nums)+1
def shift(m):
    n=int(m.group(1)); return 'N%d'%(n+k+2) if n>=first else m.group(0)
rest=[re.sub(r'\bN(\d+)\b',shift,l) for l in body[i:]]
pad=[]; prev='N2'
for j in range(k):
    pad.append('N%d add.wrap %s N2 -> T4'%(first+j,prev)); prev='N%d'%(first+j)
pad.append('N%d constant 0 -> T4'%(first+k))
pad.append('N%d bit.and %s N%d -> T4'%(first+k+1,prev,first+k))
br=rest[0]; assert re.search(r',N20,N21\)$',br),br
rest[0]=br.replace(',N20,N21)',',N%d,N21)'%(first+k+1))
lines[a:b]=body[:i]+pad+rest
open(sys.argv[3],'w').write('\n'.join(lines))

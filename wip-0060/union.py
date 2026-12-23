# keep both sides of each conflict, other branch's (lower ADR) after ours
import re,sys
p=sys.argv[1]; s=open(p).read()
s,n=re.subn(r'<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n',lambda m:m[1]+m[2],s,flags=re.S); print('conflicts',n); open(p,'w').write(s)

import re,glob,os,sys
c={}
for p in glob.glob('F*.v'):
    c[p[:-2]]=set(re.findall(r'entity=(F\d+) ',open(p).read()))
import json; json.dump({k:sorted(v) for k,v in c.items()},open(sys.argv[1],'w'))

import sys,re
sys.path.insert(0,'gen')
import dc, pickle
d=dc.d
import io
cache={}
pat=sys.argv[1]
for n in d:
    try: t=dc.dc(n)
    except Exception as e: continue
    cache[n]=t
    for l in t.split('\n'):
        if re.search(pat,l): print(n,t.split()[1][:8],l.strip()[:200])
pickle.dump(cache,open('dc.pkl','wb'))

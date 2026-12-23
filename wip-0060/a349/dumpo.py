import sys
sys.path.insert(0,'/tmp/claude-0/s/057629755247/scratchpad/a349')
from apply_oracle import views
root, vs = views(sys.argv[1])
import os
os.makedirs(sys.argv[2], exist_ok=True)
for f, v in vs.items():
    open('%s/%s' % (sys.argv[2], f), 'w').write(v)
print(root, len(vs))

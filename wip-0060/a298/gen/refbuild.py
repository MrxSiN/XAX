import sys,hashlib
sys.path.insert(0, sys.argv[1])
import xax_compiler as C, xax_build as B
r=C.StoreReader(open(sys.argv[2],'rb').read())
res=B.build(r, C.decode_snapshot(r.get(r.root_cid), r.get).request_root) if hasattr(C,"decode_snapshot") else B.build(r, B.decode_snapshot(r.get(r.root_cid), r.get).request_root)
a=res.artifact
data=a if isinstance(a,bytes) else getattr(a,'data',None)
if data is None: print([x for x in dir(a) if not x.startswith('_')]); sys.exit(1)
open(sys.argv[3],'wb').write(data); print(len(data), hashlib.sha256(data).hexdigest()[:16])

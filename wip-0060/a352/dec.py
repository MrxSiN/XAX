import sys,struct
sys.path[:0]=['/home/user/wt/resource-bounds/compiler/src','/home/user/wt/resource-bounds/compiler/reference']
from xax_selfhost_diagnostics import decode_record
from xax_compiler import StoreReader, Kind
for p in sys.argv[1:]:
    d=open(p,'rb').read(); w=struct.unpack('<%dQ'%(len(d)//8),d)
    r=decode_record(w); print(p, len(d), r.code, r.rule, r.expected, r.actual, r.entity[:16] if r.entity else r.entity)
    store=p.rsplit('.',1)[0]+'.xax'
    try:
        for o in StoreReader(open(store,'rb').read()).objects():
            if o.cid.hex()==r.entity: print('   entity kind', o.kind.name)
    except Exception as e: print('  ',e)

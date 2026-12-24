import sys
sys.path[:0]=['/home/user/wt/browser-workload/compiler/reference','/home/user/wt/browser-workload/compiler/src']
import xax_compiler as x
from xax_web import web_api
from pathlib import Path
r=x.StoreReader(Path('/home/user/wt/browser-workload/compiler/bootstrap/evolution/native/0060/wasm-jsonmin.xax').read_bytes())
held=set(r.object_cids)
api=web_api()
b8=x.bits_type(8); b32=x.bits_type(32)
rw=x.pointer_type(b8,x.Permission.READ_WRITE,1,space=2)
rd=x.pointer_type(b8,x.Permission.READ,1,space=2)
mem=x.memory_effect_type(); page=api.page_effect
def web(name,i,o): return x.foreign_function_symbol(b'xax-web-v1',name,i,o,abi=b'wasm32-import')
copy=web(b'body_text_copy',(rw,b32,page,mem),(b32,page,mem))
setb=web(b'set_body_text',(rd,b32,page,mem),(page,mem))
click=api.body_on_click
for n,o in [('rw',rw),('rd',rd),('b32',b32),('b8',b8),('mem',mem),('page',page),('entry_code',api.event_entry_code),('entry',api.event_entry),('stackrw',api.bytes_rw),('b32',b32)]:
    print(n,o.cid.hex(),o.cid in held,o.kind,o.body.hex(),[c.hex()[:8] for c in o.refs] if hasattr(o,'refs') else '')
for n,o in [('copy',copy),('set',setb),('click',click)]:
    print(n,o.cid.hex(),o.kind,[c.hex()[:8] for c in o.refs])
t=x.wasm32_browser_target()
print([a for a in dir(t) if not a.startswith('_')])

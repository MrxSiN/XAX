exec(open('/tmp/claude-0/s/814335570761/scratchpad/k-web/decl.py').read().split("for n,o in [('rw'")[0])
def line(o):
    import dataclasses
    f={k:getattr(o,k) for k in o.__dataclass_fields__}
    return f
for n,o in [('copy',copy),('set',setb),('click',click)]: print(n,line(o))

# scratch encoder for the committed fixture stores of ADR-498 (operations 79..95); writes <out>/checked-*.xax and checked-traps.tsv
import sys, os
sys.path.insert(0, '/tmp/claude-0/s/057629755247/scratchpad/a349')
exec(open('/tmp/claude-0/s/057629755247/scratchpad/a349/mk.py').read())
exec(open('/tmp/claude-0/s/057629755247/scratchpad/a349/diff/edges.py').read().split('def define')[1].join(['def define', '']) if False else '')
src = open('/tmp/claude-0/s/057629755247/scratchpad/a349/diff/edges.py').read()
exec(src[src.index('def define'):src.index('def run(')])
OUT = sys.argv[1]; T = x86_64_windows_pe_target()
NAMES = dict(zip(range(79, 96), '''add.checked.u add.checked.s sub.checked.u sub.checked.s mul.checked.u mul.checked.s
add.sat.u add.sat.s sub.sat.u sub.sat.s mul.sat.u mul.sat.s sdiv srem add.wrap.intended sub.wrap.intended
mul.wrap.intended'''.split()))
rows = []
for n in (1, 8, 16, 32, 64):
    t = bits_type(n); b64 = bits_type(64); b1 = bits_type(1)
    objects = {}; ops = {}
    for op in NAMES:
        g = GraphBuilder(); bl = g.block(t, t)
        bl.ret(bl.op1(op, (bl.params[0], bl.params[1]), t))
        ops[op] = g.function((t, t), (t,)); objects.update(g.objects)
    m = (1 << n) - 1; S = 1 << (n - 1)
    vals = sorted({0, 1 & m, m, S, (S - 1) & m})
    g = GraphBuilder(); bl = g.block(); g.track(*ops.values())
    count = bl.const(b64, 0); checks = 0
    for op in NAMES:
        for a in vals:
            for b in vals:
                trap, value = define(op, a, b, n)
                if trap: continue
                r = bl.op1(Operation.CALL_DIRECT, (bl.const(t, a), bl.const(t, b)), t, entity=ops[op])
                ne = bl.op1(Operation.INT_COMPARE, (r, bl.const(t, value)), b1, attributes=(2,))
                count = bl.op1(Operation.ADD_WRAP, (count, bl.op1(Operation.INT_ZERO_EXTEND, (ne,), b64)), b64)
                checks += 1
    bl.ret(count)
    edges = g.function((), (b64,)); objects.update(g.objects)
    open('%s/checked-w%d.xax' % (OUT, n), 'wb').write(store(edges, objects.values(), T))
    rows.append(('checked-w%d.xax' % n, 'edges (%d checks)' % checks, edges.cid.hex(), '', '0'))
    for op in NAMES:
        seen = set()
        for a in (S, m, (S - 1) & m, 1 & m, 0):
            for b in (m, 0, (S - 1) & m, 1 & m, S):
                trap, value = define(op, a, b, n)
                if trap and trap not in seen:
                    seen.add(trap)
                    rows.append(('checked-w%d.xax' % n, NAMES[op], ops[op].cid.hex(), '%d %d' % (a, b), 'trap %02d' % trap))
open(OUT + '/checked-traps.tsv', 'w', newline='\n').write('store\tfunction\tfunction CID\targuments\texpected\n' + ''.join('\t'.join(r) + '\n' for r in rows))

def reject(name, params, returns, op, operands):
    g = GraphBuilder(); bl = g.block(*params)
    bl.ret(bl.op1(op, tuple(bl.params[i] for i in operands), returns))
    f = g.function(params, (returns,))
    open('%s/checked-reject-%s.xax' % (OUT, name), 'wb').write(store(f, g.objects.values(), T))
b32, b64 = bits_type(32), bits_type(64)
reject('one-operand', (b32, b32), b32, 79, (0,))
reject('three-operands', (b32, b32), b32, 85, (0, 1, 0))
reject('mixed-widths', (b32, b64), b32, 83, (0, 1))
reject('result-width', (b32, b32), b64, 80, (0, 1))
f32 = float_type(FloatFormat.BINARY32)
reject('float', (f32, f32), f32, 91, (0, 1))
reject('unknown-96', (b32, b32), b32, 96, (0, 1))

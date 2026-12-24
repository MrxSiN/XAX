# scratch generator: batches 04 and 05, heap.view in the wasm lowering (never committed)
# usage: python3 gen4.py <driver in> <driver mid> <driver out> <batchdir>
# 04: pointer extents as the verifier proves them (view triples of function parameters and node results, propagated over
# block edges by meet). 05: heap.view itself (null test, then the base pointer).
import os, re, sys
sys.path.insert(0, '/tmp/claude-0/s/814335570761/scratchpad/w-bounds')
sys.path.insert(0, '/tmp/claude-0/s/814335570761/scratchpad/k-wasm')
from gen import CIDS, NONE, WA, D, G, DP, GP, TYPE_BODY, xaxc, listing, find, view
from gen2 import blocks, join, params
from xv import Fn

MORE = {'lower': '5d83055cfa109995',    # lowers one function: calls the local and extent pass, then the blocks
        'locals': '77b6d47c6c8ed6b6',   # that pass (assigns locals; extents of stack storage)
        'dispatch': '087a2c6ddd735cce', # node dispatcher (with batch 01)
        'rotate': '0c026e3c4ad709da'}
NB, ENTRY, BLK, NODE, VAL, IDS, NV = WA + 3, WA + 4, WA + 5, WA + 6, WA + 8, WA + 9, WA + 7
OBJECTS = 29360137
TOP, KNOWN, NOT = 0, 1, 2
VIEWS = ['d', 'dv', 'dm', 'g', 'gv', 'gm']

def helper(f, target, args, returns=1, save=None):
    """Calls target(args..., views), stores the views back, returns the first result."""
    s = f.call(target, list(args) + VIEWS, ['u64'] + D + G)
    for k, n in enumerate(VIEWS):
        f.set(n, s[k + 1])
    if save:
        f.set(save, s[0])
    return s[0]

def helper_g(f, target, args, save=None):
    s = f.call(target, list(args) + ['g', 'gv', 'gm'], ['u64'] + G)
    for k, n in enumerate(('g', 'gv', 'gm')):
        f.set(n, s[k + 1])
    if save:
        f.set(save, s[0])

def extent_of_type():
    """The extent a heap-view token type states, 0 for any other type."""
    f = Fn('wasm_view_type_extent', [('ty', 'u64')] + DP + GP, ['u64'] + D + G,
           [(n, 'u64') for n in ('body', 'p', 'v', 'm', 'b', 's')])
    for n in ('body', 'p', 'v', 'b', 's'):
        f.set(n, 0)
    f.set('m', 1)
    f.cbr(f.cmp('ty', f.load('g', OBJECTS), 3), 'object', 'no')
    f.block('object')
    f.set('body', f.load('g', f.add(f.load('g', TYPE_BODY), 'ty')))
    f.cbr(f.cmp(f.load('d', f.sub('body', 1)), 0, 2), 'sized', 'no')
    for label, at, value, nxt in (('sized', 0, 4, 'kind0'), ('kind0', 1, 129, 'kind1'), ('kind1', 2, 2, 'state')):
        f.block(label)
        f.cbr(f.cmp(f.load('d', f.add('body', at)), value, 1), nxt, 'no')
    f.block('state')
    f.set('s', f.load('d', f.add('body', 3)))
    f.cbr(f.cmp(f.add(f.eq('s', 1), f.eq('s', 2)), 0, 2), 'flags', 'no')
    f.block('flags')
    f.set('p', f.add('body', 5))
    f.cbr(f.cmp(f.load('d', f.add('body', 4)), 128, 3), 'digit', 'no')
    f.block('digit')
    f.set('b', f.load('d', 'p'))
    f.set('v', f.add('v', f.mul(f.band('b', 127), 'm')))
    f.set('m', f.mul('m', 128))
    f.set('p', f.add('p', 1))
    f.cbr(f.cmp('b', 128, 3), 'done', 'digit')
    f.block('done'); f.ret('v', *VIEWS)
    f.block('no'); f.ret(0, *VIEWS)
    return f

def view_fact():
    """A pointer value followed by a heap-view token value has the token type's extent."""
    f = Fn('wasm_view_fact', [('value', 'u64')] + DP + GP, ['u64'] + D + G, [(n, 'u64') for n in ('row', 'ty', 'x')])
    for n in ('row', 'ty', 'x'):
        f.set(n, 0)
    f.set('row', f.add(f.load('g', VAL), f.mul('value', 9)))
    f.set('ty', f.load('g', 'row'))
    f.cbr(f.cmp('ty', f.load('g', OBJECTS), 3), 'object', 'done')
    f.block('object')
    body = f.load('g', f.add(f.load('g', TYPE_BODY), 'ty'))
    f.cbr(f.cmp(f.load('d', body), 2, 1), 'pointer', 'done')
    f.block('pointer')
    helper(f, '@wasm_view_type_extent', [f.load('g', f.add('row', 9))], save='x')
    f.cbr(f.cmp('x', 0, 2), 'fact', 'done')
    f.block('fact')
    f.store('g', f.add('row', 3), 'x')
    f.store('g', f.add('row', 4), KNOWN)
    f.br('done')
    f.block('done'); f.ret(1, *VIEWS)
    return f

def meet():
    """Lowers value's extent by one incoming fact (flag KNOWN or NOT); 1 when it changed."""
    f = Fn('wasm_extent_meet', [('value', 'u64'), ('flag', 'u64'), ('x', 'u64')] + GP, ['u64'] + G,
           [(n, 'u64') for n in ('row', 'was')])
    for n in ('row', 'was'):
        f.set(n, 0)
    f.set('row', f.add(f.load('g', VAL), f.mul('value', 9)))
    f.set('was', f.load('g', f.add('row', 4)))
    f.cbr(f.cmp('was', NOT, 1), 'same', 'live')
    f.block('live')
    f.cbr(f.cmp('was', TOP, 1), 'first', 'second')
    f.block('first')
    f.store('g', f.add('row', 4), 'flag')
    f.store('g', f.add('row', 3), 'x')
    f.br('changed')
    f.block('second')
    f.cbr(f.cmp('flag', NOT, 1), 'lower', 'compare')
    f.block('compare')
    f.cbr(f.cmp(f.load('g', f.add('row', 3)), 'x', 1), 'same', 'lower')
    f.block('lower')
    f.store('g', f.add('row', 4), NOT)
    f.br('changed')
    f.block('changed'); f.ret(1, 'g', 'gv', 'gm')
    f.block('same'); f.ret(0, 'g', 'gv', 'gm')
    return f

def edge():
    """Meets the arguments of one edge (target, argument start, count at word at) into the target's parameters."""
    f = Fn('wasm_extent_edge', [('at', 'u64')] + GP, ['u64'] + G,
           [(n, 'u64') for n in ('to', 'start', 'n', 'i', 'arg', 'row', 'flag', 'c', 'changed')])
    for n in ('to', 'start', 'n', 'i', 'arg', 'row', 'flag', 'c', 'changed'):
        f.set(n, 0)
    f.set('to', f.load('g', f.add(f.add(f.load('g', BLK), f.mul(f.load('g', 'at'), 14)), 1)))
    f.set('start', f.load('g', f.add('at', 1)))
    f.set('n', f.load('g', f.add('at', 2)))
    f.br('next')
    f.block('next')
    f.cbr(f.cmp('i', 'n', 3), 'take', 'done')
    f.block('take')
    f.set('arg', f.load('g', f.add(f.load('g', IDS), f.add('start', 'i'))))
    f.set('row', f.add(f.load('g', VAL), f.mul('arg', 9)))
    f.set('flag', f.load('g', f.add('row', 4)))
    f.cbr(f.cmp('flag', TOP, 1), 'step', 'meet')
    f.block('meet')
    helper_g(f, '@wasm_extent_meet', [f.add('to', 'i'), 'flag', f.load('g', f.add('row', 3))], save='c')
    f.set('changed', f.bor('changed', 'c'))
    f.br('step')
    f.block('step')
    f.set('i', f.add('i', 1)); f.br('next')
    f.block('done'); f.ret('changed', 'g', 'gv', 'gm')
    return f

def extents():
    """The verifier's pointer extents for the function in the tables: a value's flag ends KNOWN (word 3 its extent) or 0."""
    names = ('b', 'blk', 'node', 'end', 'row', 'op', 'r', 'rend', 'i', 'iend', 'changed', 'c', 'kind', 'src', 'flag', 'x', 'off')
    f = Fn('wasm_view_extents', DP + GP, ['u64'] + D + G, [(n, 'u64') for n in names])
    for n in names:
        f.set(n, 0)
    def block_of():
        f.set('blk', f.add(f.load('g', BLK), f.mul('b', 14)))
    def value(v, word):
        return f.add(f.add(f.load('g', VAL), f.mul(v, 9)), word)
    # 1. every value's starting fact
    f.br('seed')
    f.block('seed')
    f.cbr(f.cmp('b', f.load('g', NB), 3), 'sblock', 'round')
    f.block('sblock')
    block_of()
    f.set('i', f.load('g', f.add('blk', 1)))
    f.set('iend', f.add('i', f.load('g', f.add('blk', 2))))
    f.set('flag', TOP)
    f.cbr(f.cmp('b', f.load('g', ENTRY), 1), 'sentry', 'sparam')
    f.block('sentry')
    f.set('flag', NOT)
    f.br('sparam')
    f.block('sparam')
    f.cbr(f.cmp('i', 'iend', 3), 'sset', 'striples')
    f.block('sset')                                      # only views (address space 2) take extents over edges
    body = f.load('g', f.add(f.load('g', TYPE_BODY), f.load('g', value('i', 0))))
    f.cbr(f.cmp(f.add(f.eq(f.load('d', body), 2), f.eq(f.load('d', f.add(body, 1)), 2)), 2, 1), 'sview', 'sother')
    f.block('sother')
    f.store('g', value('i', 4), NOT)
    f.br('sstep')
    f.block('sview')
    f.store('g', value('i', 4), 'flag')
    f.br('sstep')
    f.block('sstep')
    f.set('i', f.add('i', 1)); f.br('sparam')
    f.block('striples')
    f.cbr(f.cmp('flag', NOT, 1), 'sinit', 'snodes')
    f.block('sinit')
    f.set('i', f.load('g', f.add('blk', 1)))
    f.br('striple')
    f.block('striple')                                   # entry parameters: borrowed view triples
    f.cbr(f.cmp(f.add('i', 1), 'iend', 3), 'sfact', 'snodes')
    f.block('sfact')
    helper(f, '@wasm_view_fact', ['i'])
    f.set('i', f.add('i', 1)); f.br('striple')
    f.block('snodes')
    f.set('node', f.load('g', f.add('blk', 3)))
    f.set('end', f.add('node', f.load('g', f.add('blk', 4))))
    f.br('snode')
    f.block('snode')
    f.cbr(f.cmp('node', 'end', 3), 'skind', 'sblocknext')
    f.block('sblocknext')
    f.set('b', f.add('b', 1)); f.br('seed')
    f.block('skind')
    f.set('row', f.add(f.load('g', NODE), f.mul('node', 10)))
    f.set('op', f.load('g', 'row'))
    f.set('r', f.load('g', f.add('row', 6)))
    f.set('rend', f.add('r', f.load('g', f.add('row', 7))))
    f.cbr(f.cmp('op', 7, 1), 'snext', 'skind8')          # stack.alloc: already set
    f.block('skind8')
    f.cbr(f.cmp(f.add(f.eq('op', 8), f.eq('op', 56)), 0, 2), 'sderived', 'skind73')
    f.block('sderived')
    f.store('g', value('r', 4), TOP)
    f.br('snext')
    f.block('skind73')
    f.cbr(f.cmp('op', 73, 1), 'srebase', 'sresults')
    f.block('srebase')
    f.store('g', value('r', 3), f.load('d', f.add(f.load('g', f.add('row', 4)), 1)))
    f.store('g', value('r', 4), KNOWN)
    f.br('snext')
    f.block('sresults')                                  # calls and heap.view: view triples among the results
    f.cbr(f.cmp('r', 'rend', 3), 'sresult', 'snext')
    f.block('sresult')
    f.store('g', value('r', 4), NOT)
    f.cbr(f.cmp(f.add('r', 1), 'rend', 3), 'srfact', 'srstep')
    f.block('srfact')
    helper(f, '@wasm_view_fact', ['r'])
    f.br('srstep')
    f.block('srstep')
    f.set('r', f.add('r', 1)); f.br('sresults')
    f.block('snext')
    f.set('node', f.add('node', 1)); f.br('snode')
    # 2. propagate over derived pointers and block edges until nothing changes (each value only goes TOP, KNOWN, NOT)
    f.block('round')
    f.set('changed', 0)
    f.set('b', 0)
    f.br('rblocks')
    f.block('rblocks')
    f.cbr(f.cmp('b', f.load('g', NB), 3), 'rblock', 'rdone')
    f.block('rblock')
    block_of()
    f.set('node', f.load('g', f.add('blk', 3)))
    f.set('end', f.add('node', f.load('g', f.add('blk', 4))))
    f.br('rnode')
    f.block('rnode')
    f.cbr(f.cmp('node', 'end', 3), 'rkind', 'rterm')
    f.block('rkind')
    f.set('row', f.add(f.load('g', NODE), f.mul('node', 10)))
    f.set('op', f.load('g', 'row'))
    f.cbr(f.cmp(f.add(f.eq('op', 8), f.eq('op', 56)), 0, 2), 'rsrc', 'rnext')
    f.block('rsrc')
    f.set('r', f.load('g', f.add('row', 6)))
    f.set('src', f.load('g', f.add(f.load('g', IDS), f.load('g', f.add('row', 1)))))
    f.set('flag', f.load('g', value('src', 4)))
    f.set('x', f.load('g', value('src', 3)))
    f.cbr(f.cmp('flag', TOP, 1), 'rnext', 'rsome')
    f.block('rsome')
    f.cbr(f.cmp(f.band(f.eq('flag', KNOWN), f.eq('op', 8)), 0, 2), 'roffset', 'rmeet')
    f.block('roffset')
    f.set('off', f.load('d', f.add(f.load('g', f.add('row', 4)), 1)))
    f.cbr(f.cmp('x', 'off', 3), 'rover', 'rminus')
    f.block('rover')
    f.set('flag', NOT); f.br('rmeet')
    f.block('rminus')
    f.set('x', f.sub('x', 'off')); f.br('rmeet')
    f.block('rmeet')
    helper_g(f, '@wasm_extent_meet', ['r', 'flag', 'x'], save='c')
    f.set('changed', f.bor('changed', 'c'))
    f.br('rnext')
    f.block('rnext')
    f.set('node', f.add('node', 1)); f.br('rnode')
    f.block('rterm')
    f.set('kind', f.load('g', f.add('blk', 6)))
    f.cbr(f.cmp('kind', 1, 1), 'rbr', 'rcond')
    f.block('rbr')
    helper_g(f, '@wasm_extent_edge', [f.add('blk', 8)], save='c')
    f.set('changed', f.bor('changed', 'c'))
    f.br('rblocknext')
    f.block('rcond')
    f.cbr(f.cmp('kind', 2, 1), 'rtrue', 'rblocknext')
    f.block('rtrue')
    helper_g(f, '@wasm_extent_edge', [f.add('blk', 8)], save='c')
    f.set('changed', f.bor('changed', 'c'))
    helper_g(f, '@wasm_extent_edge', [f.add('blk', 11)], save='c')
    f.set('changed', f.bor('changed', 'c'))
    f.br('rblocknext')
    f.block('rblocknext')
    f.set('b', f.add('b', 1)); f.br('rblocks')
    f.block('rdone')
    f.cbr(f.cmp('changed', 0, 2), 'round', 'settle')
    # 3. only KNOWN stays
    f.block('settle')
    f.set('i', 0)
    f.br('tnext')
    f.block('tnext')
    f.cbr(f.cmp('i', f.load('g', NV), 3), 'tone', 'done')
    f.block('tone')
    f.cbr(f.cmp(f.load('g', value('i', 4)), KNOWN, 1), 'tstep', 'tclear')
    f.block('tclear')
    f.store('g', value('i', 4), 0)
    f.br('tstep')
    f.block('tstep')
    f.set('i', f.add('i', 1)); f.br('tnext')
    f.block('done'); f.ret(1, *VIEWS)
    return f

def lower_with_extents(text, locals_handle):
    """Calls @wasm_view_extents in the block that follows a successful local pass."""
    head, out, types, order = blocks(text)
    call = [b for b in order if any(' call.direct entity=%s ' % locals_handle in l for l in out[b])]
    assert len(call) == 1, call
    term = out[call[0]][-1]
    ok = re.match(r'cbr \S+ (B\d+)\([^)]*\) (B\d+)\(', term).group(2)
    nxt = re.match(r'br (B\d+)\(', out[ok][-1]).group(1)
    b = out[nxt]
    p = params(b)
    assert len(p) == 7, p
    ren = {p[i]: 'N90000.R%d' % i for i in range(1, 7)}
    new = 'N90000 call.direct entity=@wasm_view_extents %s -> T0,T1,T2,T3,T4,T5,T3' % ' '.join(p[1:7])
    out[nxt] = [b[0], new] + [re.sub(r'\bP\d+\b', lambda m: ren.get(m.group(0), m.group(0)), l) for l in b[1:]]
    return join('wasm_lower_function', head, out, types, order)

def width_rejected(text):
    """The integer emitter's WASM-ADDRESS-POINTER-WIDTH record (its blocks B50, B53, B54) as a function of the width."""
    head, out, types, order = blocks(text)
    def body(label, names):
        ps = params(out[label])
        keep = out[label][1:-1]
        used = set(re.findall(r'\bP\d+\b', ' '.join(keep)))
        ren = {p: names[i] for i, p in enumerate(ps) if i in names}
        assert used <= set(ren), (label, used - set(ren))
        return [re.sub(r'\bP\d+\b', lambda m: ren[m.group(0)], l) for l in keep]
    assert any(' constant 6004218947849961774' in l for l in out['B50']), 'the rejection moved'
    first = body('B50', {1: 'P1', 3: 'P3', 4: 'P4', 6: 'P6', 13: 'P0'})
    second = body('B53', {4: 'P11', 6: 'P13', 13: 'P7'})
    third = body('B54', {4: 'P17', 6: 'P19'})
    end1 = re.match(r'cbr \S+ B52\(([^)]*)\)', out['B50'][-1]).group(1).split(',')
    end2 = re.match(r'br B54\(([^)]*)\)', out['B53'][-1]).group(1).split(',')
    ps1, ps2 = params(out['B50']), params(out['B53'])
    m1 = {1: 'P1', 2: 'P2', 4: 'P4', 5: 'P5'}
    state1 = [m1.get(ps1.index(x), x) if x in ps1 else x for x in (end1[i] for i in (1, 2, 3, 4, 5, 6))]
    m2 = {4: 'P11', 5: 'P12'}
    state2 = ['P8', 'P9', 'P10', 'P11', 'P12', end2[6]]
    ret = out['B54'][-1].split()
    assert ret[0] == 'ret' and len(ret) == 8, ret
    last = ret[-1]
    lines = (['B0(P0:T0,P1:T1,P2:T2,P3:T3,P4:T4,P5:T5,P6:T3)'] + first + ['br B1(P0,%s)' % ','.join(state1),
             'B1(P7:T0,P8:T1,P9:T2,P10:T3,P11:T4,P12:T5,P13:T3)'] + second + ['br B2(%s)' % ','.join(state2),
             'B2(P14:T1,P15:T2,P16:T3,P17:T4,P18:T5,P19:T3)'] + third + ['ret %s P14 P15 P16 P17 P18 %s' % (ret[1], last)])
    names = {}
    for l in lines:
        m = re.match(r'(N\d+) ', l)
        if m:
            names[m.group(1)] = 'N%d' % len(names)
    lines = [re.sub(r'\bN\d+\b', lambda m: names[m.group(0)], l) for l in lines]
    return 'define @wasm_width_rejected\n(T0,T1,T2,T3,T4,T5,T3)->(T0,T1,T2,T3,T4,T5,T3)\n' + '\n'.join(lines + types) + '\nend\n'

def view_ops(h):
    """heap.view (null test, then the base) and pointer.rebase (ADR-092's one test, as the reference writes it)."""
    names = ('row', 'op', 'x', 'r', 'a', 'w', 'al', 'sh', 'lim', 'ids')
    f = Fn('wasm_view_ops', [('node', 'u64')] + DP + GP, ['u64'] + D + G, [(n, 'u64') for n in names])
    def emit(name, *args):
        s = helper(f, h[name], args)
        lab = 'ok%d' % len(f.blocks)
        f.cbr(f.cmp(s, NONE, 1), 'fail', lab)
        f.block(lab)
    def body_of(v):
        ty = f.load('g', f.add(f.load('g', VAL), f.mul(v, 9)))
        return f.load('g', f.add(f.load('g', TYPE_BODY), ty))
    for n in names:
        f.set(n, 0)
    f.set('row', f.add(f.load('g', NODE), f.mul('node', 10)))
    f.set('op', f.load('g', 'row'))
    f.cbr(f.cmp(f.add(f.eq('op', 61), f.eq('op', 73)), 0, 2), 'ours', 'other')
    f.block('ours')
    f.set('ids', f.add(f.load('g', IDS), f.load('g', f.add('row', 1))))
    f.set('x', f.load('g', 'ids'))
    f.set('r', f.load('g', f.add('row', 6)))
    f.cbr(f.cmp('op', 61, 1), 'view', 'rebase')
    f.block('view')
    emit('local_get', 'x')
    for byte in (0x45, 0x04, 0x40, 0x00, 0x0B):          # i32.eqz; if; unreachable; end
        emit('emit_byte', byte)
    f.br('give')
    f.block('rebase')
    f.set('a', f.load('g', f.add('ids', 1)))
    f.set('w', f.load('d', f.add(body_of('a'), 1)))
    f.cbr(f.cmp('w', 32, 1), 'sized', 'width')
    f.block('width')
    f.cbr(f.cmp('w', 64, 1), 'named', 'fail')
    f.block('named')
    s = helper(f, '@wasm_width_rejected', ['w'])
    f.ret(s, *VIEWS)
    f.block('sized')
    f.cbr(f.cmp(f.load('g', f.add(f.add(f.load('g', VAL), f.mul('x', 9)), 4)), 0, 2), 'known', 'fail')
    f.block('known')
    f.set('al', f.load('d', f.add(body_of('r'), 4)))
    f.cbr(f.cmp('al', 128, 3), 'small', 'fail')
    f.block('small')
    f.set('w', 1)
    f.br('log')
    f.block('log')
    f.cbr(f.cmp('w', 'al', 3), 'twice', 'logged')
    f.block('twice')
    f.set('w', f.mul('w', 2))
    f.set('sh', f.add('sh', 1))
    f.br('log')
    f.block('logged')
    attr = f.load('d', f.add(f.load('g', f.add('row', 4)), 1))
    ext = f.load('g', f.add(f.add(f.load('g', VAL), f.mul('x', 9)), 3))
    f.set('lim', f.udiv(f.sub(ext, attr), 'al'))
    emit('local_get', 'a')
    emit('local_get', 'x')
    emit('emit_byte', 0x6B)                              # i32.sub
    f.cbr(f.cmp('sh', 0, 2), 'turn', 'compare')
    f.block('turn')
    emit('iconst', 'sh', 0)
    emit('emit_byte', 0x78)                              # i32.rotr
    f.br('compare')
    f.block('compare')
    emit('iconst', 'lim', 0)
    for byte in (0x4B, 0x04, 0x40, 0x00, 0x0B):          # i32.gt_u; if; unreachable; end
        emit('emit_byte', byte)
    f.set('x', 'a')
    f.br('give')
    f.block('give')
    emit('local_get', 'x')
    emit('local_set', 'r')
    f.ret(1, *VIEWS)
    f.block('other'); f.ret(0, *VIEWS)
    f.block('fail'); f.ret(NONE, *VIEWS)
    return f

def extension(rotate_handle):
    f = Fn('wasm_extension', [('node', 'u64')] + DP + GP, ['u64'] + D + G, [('s', 'u64')])
    f.set('s', 0)
    helper(f, rotate_handle, ['node'], save='s')
    f.cbr(f.cmp('s', 0, 1), 'next', 'done')
    f.block('next')
    helper(f, '@wasm_view_ops', ['node'], save='s')
    f.br('done')
    f.block('done'); f.ret('s', *VIEWS)
    return f

def step(src, mid, out, work):
    root, handles = listing(src, work)
    h = {k: find(handles, v) for k, v in MORE.items()}
    lower = lower_with_extents(view(src, h['lower'], work), h['locals'])
    defs = [extent_of_type(), view_fact(), meet(), edge(), extents()]
    batch = ['R ' + root, h['lower']] + [d.emit().rstrip('\n') for d in defs] + [lower.rstrip('\n'), 'replace %s @wasm_lower_function' % h['lower']]
    open(work + '/04-view-extents.batch', 'w').write('\n'.join(batch) + '\n')
    if not os.environ.get('ONLY05'):
        xaxc('edit', src, work + '/04-view-extents.batch', mid)
    root, handles = listing(mid, work)
    h = {k: find(handles, v) for k, v in {'dispatch': MORE['dispatch'], 'rotate': MORE['rotate'], **{k: CIDS[k] for k in ('local_get', 'local_set', 'emit_byte', 'iconst', 'integer')}}.items()}
    text = view(mid, h['dispatch'], work)
    head, body = text.split('\n')[:3], text.rstrip('\n').split('\n')[3:]
    assert text.count('entity=%s ' % h['rotate']) == 1
    disp = 'define @wasm_dispatch\n' + '\n'.join([head[2]] + body).replace('entity=%s ' % h['rotate'], 'entity=@wasm_extension ') + '\nend\n'
    batch = ['R ' + root, h['dispatch'], width_rejected(view(mid, h['integer'], work)).rstrip('\n'), view_ops(h).emit().rstrip('\n'), extension(h['rotate']).emit().rstrip('\n'), disp.rstrip('\n'),
             'replace %s @wasm_dispatch' % h['dispatch']]
    open(work + '/05-view-ops.batch', 'w').write('\n'.join(batch) + '\n')
    xaxc('edit', mid, work + '/05-view-ops.batch', out)

if __name__ == '__main__':
    src, mid, out, work = sys.argv[1:5]
    os.makedirs(work, exist_ok=True)
    step(src, mid, out, work)

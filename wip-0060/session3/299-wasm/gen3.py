# scratch generator: batch 02, call.group_member in the wasm lowering, as parse_function_graph rewrites it (never committed)
# usage: python3 -I gen3.py <driver in> <driver out> <batchdir>
import os, re, sys
sys.path.insert(0, '/tmp/claude-0/s/814335570761/scratchpad/w-bounds')
sys.path.insert(0, '/tmp/claude-0/s/814335570761/scratchpad/k-wasm')
from gen import CIDS, NONE, D, G, DP, GP, xaxc, listing, find, view
from gen2 import blocks, join, edges, params
from xv import Fn

MORE = {'record': 'c00714a0a3f9c9cd',   # one node record of the decoded graph stream (shared with the native backends)
        'closure': '51bd11f0bb589562',  # wasm function closure and per-node checks
        'nodes': '05843925f02cdc8d'}    # wasm node and value tables
G_RECORD, G_REFTAB, G_MTAB, G_GROUPOF = 29360136, 29360146, 29360162, 29360163
MEMBER = 1 << 32   # entity field of a group call: MEMBER + member index (reference indices are below it)
GROUP_CALL, CALL = 4, 5
VIEWS = ['d', 'dv', 'dm', 'g', 'gv', 'gm']

def record(h):
    """The shared record reader, then call.group_member becomes call.direct of a tagged member index."""
    f = Fn('wasm_node_record', [('pos', 'u64')] + DP + GP, ['u64'] + D + G, [('next', 'u64'), ('rec', 'u64'), ('member', 'u64')])
    for n in ('next', 'rec', 'member'):
        f.set(n, 0)
    s = f.call(h['record'], ['pos'] + VIEWS, ['u64'] + D + G)
    f.set('next', s[0])
    for k, n in enumerate(VIEWS):
        f.set(n, s[k + 1])
    f.cbr(f.cmp('next', NONE, 1), 'done', 'read')
    f.block('read')
    f.set('rec', f.load('g', G_RECORD))
    f.cbr(f.cmp(f.load('g', 'rec'), GROUP_CALL, 1), 'group', 'done')
    f.block('group')
    f.set('member', f.load('d', f.add('pos', 1)))       # the word after the operation
    f.store('g', 'rec', CALL)
    f.store('g', f.add('rec', 1), f.add('member', MEMBER))
    f.br('done')
    f.block('done'); f.ret('next', *VIEWS)
    return f

def callee():
    """(entity field, graph, function) -> the callee's object index, NONE when there is none."""
    f = Fn('wasm_callee_object', [('ref', 'u64'), ('graph', 'u64'), ('f', 'u64')] + DP + GP, ['u64'] + D + G,
           [('out', 'u64'), ('group', 'u64'), ('member', 'u64'), ('tbl', 'u64')])
    for n in ('group', 'member', 'tbl'):
        f.set(n, 0)
    f.set('out', NONE)
    f.cbr(f.cmp('ref', NONE, 1), 'done', 'some')
    f.block('some')
    f.cbr(f.cmp('ref', MEMBER, 3), 'local', 'group')
    f.block('local')
    f.set('tbl', f.load('g', f.add(f.load('g', G_REFTAB), 'graph')))
    f.set('out', f.load('g', f.add('tbl', 'ref')))
    f.br('done')
    f.block('group')
    f.set('member', f.sub('ref', MEMBER))
    f.set('group', f.load('g', f.add(f.load('g', G_GROUPOF), 'f')))
    f.cbr(f.cmp('group', NONE, 1), 'done', 'members')
    f.block('members')
    f.set('tbl', f.load('g', f.add(f.load('g', G_MTAB), 'group')))
    f.cbr(f.cmp('tbl', NONE, 1), 'done', 'count')
    f.block('count')
    f.cbr(f.cmp('member', f.load('g', 'tbl'), 3), 'pick', 'done')
    f.block('pick')
    f.set('out', f.load('g', f.add(f.add('tbl', 1), 'member')))
    f.br('done')
    f.block('done'); f.ret('out', *VIEWS)
    return f

def use_record(line, h):
    assert ' call.direct entity=%s ' % h['record'] in line, line
    return line.replace('entity=%s ' % h['record'], 'entity=@wasm_node_record ')

def closure(text, h):
    head, out, types, order = blocks(text)
    b = out['B57']
    hits = [i for i, l in enumerate(b) if ' call.direct entity=%s ' % h['record'] in l]
    assert len(hits) == 1
    b[hits[0]] = use_record(b[hits[0]], h)
    # B77 looked the callee up in the function's reference table: ask wasm_callee_object instead
    b = out['B77']
    p = params(b)
    first = [i for i, l in enumerate(b) if l.endswith('constant %d -> T0' % G_REFTAB)]
    assert len(first) == 1
    start = first[0]
    loads = [i for i, l in enumerate(b) if ' checked.load.bits.le ' in l]
    assert len(loads) == 3, loads
    obj = b[loads[-1]].split()[0]
    ref, graph, f_ = p[18], p[14], p[13]     # entity field, graph object, function object
    assert any(l.endswith('add.wrap %s %s -> T0' % (b[loads[0]].split()[0], graph)) for l in b), graph
    assert any(l.endswith('add.wrap %s %s -> T0' % (b[loads[1]].split()[0], ref)) for l in b), ref
    views = p[1:7]
    call = 'N90000 call.direct entity=@wasm_callee_object %s %s %s %s -> T0,T1,T2,T3,T4,T5,T3' % (ref, graph, f_, ' '.join(views))
    tail = b[loads[-1] + 1:]
    ren = {obj + '.R1': 'N90000.R6', obj: 'N90000'}
    ren.update({views[i]: 'N90000.R%d' % (i + 1) for i in range(6)})
    sub = lambda l: re.sub(r'\b[NP]\d+(\.R\d+)?\b', lambda m: ren.get(m.group(0), m.group(0)), l)
    out['B77'] = b[:start] + [call] + [sub(l) for l in tail]
    return join('wasm_closure', head, out, types, order)

def nodes(text, h):
    head, out, types, order = blocks(text)
    hits = [(k, i) for k in order for i, l in enumerate(out[k]) if ' call.direct entity=%s ' % h['record'] in l]
    assert len(hits) == 2, hits
    for k, i in hits:
        out[k][i] = use_record(out[k][i], h)
    b = out['B45']
    names = lambda i: b[i].split()[0]
    tab = [i for i, l in enumerate(b) if l.endswith('constant %d -> T0' % G_REFTAB)]
    assert len(tab) == 1
    loads = [i for i, l in enumerate(b) if ' checked.load.bits.le ' in l and i > tab[0]]
    assert len(loads) >= 3, loads
    last = names(loads[2])                                   # G18[f][ref or 0]
    store = [i for i, l in enumerate(b) if ' checked.store.bits.le ' in l and i > loads[2]][0]
    value = b[store].split()[4]                              # NONE when the record has no entity
    end = [i for i, l in enumerate(b) if l.startswith(value + ' ')][0]
    assert b[store].split()[5] == last + '.R1' and end < store, (b[store], last)
    before = [l for l in b[:tab[0]] if ' checked.load.bits.le ' in l][-1].split()[0]   # the entity field
    add = [l for l in b if re.match(r'N\d+ add\.wrap %s P\d+ -> T0$' % b[loads[0]].split()[0], l)]
    assert len(add) == 1
    graph = add[0].split()[3]
    p = params(b)
    views = p[1:7]
    function = p[0]                                          # the parameter this view function was called with
    call = 'N90000 call.direct entity=@wasm_callee_object %s %s %s %s %s.R1 -> T0,T1,T2,T3,T4,T5,T3' % (
        before, graph, function, ' '.join(views[:5]), before)
    removed = {l.split()[0] for l in b[tab[0]:end + 1]}
    tail = b[end + 1:]
    ren = {value: 'N90000', last + '.R1': 'N90000.R6'}
    ren.update({views[i]: 'N90000.R%d' % (i + 1) for i in range(5)})
    sub = lambda l: re.sub(r'\b[NP]\d+(\.R\d+)?\b', lambda m: ren.get(m.group(0), m.group(0)), l)
    tail = [sub(l) for l in tail]
    left = {t for l in tail for t in re.findall(r'\bN\d+\b', l)} & removed
    assert not left, left
    out['B45'] = b[:tab[0]] + [call] + tail
    return join('wasm_nodes', head, out, types, order)

def step(src, outstore, work):
    root, handles = listing(src, work)
    h = {k: find(handles, v) for k, v in MORE.items()}
    c = closure(view(src, h['closure'], work), h)
    n = nodes(view(src, h['nodes'], work), h)
    batch = ['R ' + root, h['closure'], record(h).emit().rstrip('\n'), callee().emit().rstrip('\n'), c.rstrip('\n'), n.rstrip('\n'),
             'replace %s @wasm_closure' % h['closure'], 'replace %s @wasm_nodes' % h['nodes']]
    open(work + '/02-group.batch', 'w').write('\n'.join(batch) + '\n')
    xaxc('edit', src, work + '/02-group.batch', outstore)

if __name__ == '__main__':
    src, outstore, work = sys.argv[1:4]
    os.makedirs(work, exist_ok=True)
    step(src, outstore, work)

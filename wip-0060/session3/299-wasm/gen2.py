# scratch generator: batch 03, more than one machine result for internal wasm calls (never committed)
# usage: python3 -I gen2.py <driver in> <driver out> <batchdir>
import os, re, sys
sys.path.insert(0, '/tmp/claude-0/s/814335570761/scratchpad/w-bounds')
sys.path.insert(0, '/tmp/claude-0/s/814335570761/scratchpad/k-wasm')
from gen import CIDS, NONE, WA, DP, GP, D, G, xaxc, listing, find, view
from xv import Fn

MORE = {'walk': '349187b25cff7164',    # reachable-function walk and interface check
        'memory': '9305944eaefbdc5f',  # memory and call node emitter
        'local_set': CIDS['local_set'],
        'terminator': '51e7189f2a9fa58d'}  # block terminator emitter (ret pushes its values here)
DEPTH, LEGACY = WA + 18, WA + 39
MANY = 1 << 32  # weight of an aggregate result in the walk's machine-result count

def extra_results(h):
    """local.set, last first, every machine result of a direct call after the first one."""
    f = Fn('wasm_set_extra_results', [('node', 'u64')] + DP + GP, ['u64'] + D + G,
           [(n, 'u64') for n in ('row', 'first', 'n', 'j', 'i', 'vals')])
    for n in ('row', 'first', 'n', 'j', 'i', 'vals'):
        f.set(n, 0)
    f.set('row', f.add(f.load('g', WA + 6), f.mul('node', 10)))
    f.cbr(f.cmp(f.load('g', 'row'), 5, 1), 'call', 'done')   # foreign calls keep their one-result lowering
    f.block('call')
    f.set('first', f.load('g', f.add('row', 6)))
    f.set('n', f.load('g', f.add('row', 7)))
    f.set('vals', f.load('g', WA + 8))
    f.br('seek')
    f.block('seek')                                          # j: the first result that has a local
    f.cbr(f.cmp('j', 'n', 3), 'probe', 'found')
    f.block('probe')
    local = f.load('g', f.add(f.add('vals', f.mul(f.add('first', 'j'), 9)), 1))
    f.cbr(f.cmp(local, NONE, 1), 'next', 'found')
    f.block('next')
    f.set('j', f.add('j', 1)); f.br('seek')
    f.block('found')
    f.set('i', 'n'); f.br('down')
    f.block('down')
    f.cbr(f.cmp(f.add('j', 1), 'i', 3), 'take', 'done')
    f.block('take')
    f.set('i', f.sub('i', 1))
    local = f.load('g', f.add(f.add('vals', f.mul(f.add('first', 'i'), 9)), 1))
    f.cbr(f.cmp(local, NONE, 1), 'down', 'set')
    f.block('set')
    s = f.call(h['local_set'], [f.add('first', 'i'), 'd', 'dv', 'dm', 'g', 'gv', 'gm'], ['u64'] + D + G)
    for k, n in enumerate(('d', 'dv', 'dm', 'g', 'gv', 'gm')):
        f.set(n, s[k + 1])
    f.cbr(f.cmp(s[0], NONE, 1), 'fail', 'down')
    f.block('done'); f.ret(1, 'd', 'dv', 'dm', 'g', 'gv', 'gm')
    f.block('fail'); f.ret(NONE, 'd', 'dv', 'dm', 'g', 'gv', 'gm')
    return f

def blocks(text):
    """(header lines, {label: [lines]}, type lines, order) of one view."""
    lines = text.rstrip('\n').split('\n')
    head, body = lines[:3], lines[3:]
    types = [l for l in body if l.startswith('T')]
    out, order, cur = {}, [], None
    for l in body:
        if l.startswith('T'):
            continue
        m = re.match(r'(B\d+)\(', l)
        if m:
            cur = m.group(1); order.append(cur); out[cur] = []
        out[cur].append(l)
    return head, out, types, order

def params(lines):
    return [p.split(':')[0] for p in lines[0][lines[0].index('(') + 1:-1].split(',')]

def edges(cbr):
    m = re.match(r'cbr (\S+) (B\d+)\(([^)]*)\) (B\d+)\(([^)]*)\)$', cbr)
    assert m, cbr
    return m.group(1), m.group(2), m.group(3).split(','), m.group(4), m.group(5).split(',')

def join(name, head, out, types, order):
    # the batch parser wants node names in order of definition
    names = {}
    for b in order:
        for l in out[b]:
            m = re.match(r'(N\d+) ', l)
            if m:
                names[m.group(1)] = 'N%d' % len(names)
    out = {b: [re.sub(r'\bN\d+\b', lambda m: names[m.group(0)], l) for l in out[b]] for b in order}
    return 'define @%s\n%s\n' % (name, head[2]) + '\n'.join(l for b in order for l in out[b]) + '\n' + '\n'.join(types) + '\nend\n'

def ssa(lines, base):
    """Writes `$a = op ...` helper lines with fresh node names from base."""
    names = {}
    for l in lines:
        m = re.match(r'(\$\w+) = ', l)
        if m:
            names[m.group(1)] = 'N%d' % (base + len(names))
    sub = lambda l: re.sub(r'\$\w+', lambda m: names[m.group(0)], l)
    return [sub(l.replace(' = ', ' ', 1)) for l in lines], names

def walk(text):
    head, out, types, order = blocks(text)
    # block 72 classifies one return type: add MANY to the count when it is an aggregate or sum (forms 8, 9, 10)
    b = out['B72']
    cond, yes, a, no, c = edges(b[-1])
    count = params(b)[11]
    form = [l.split()[2] for l in b if ' int.compare ' in l and l.endswith('-> T6 [1]') and l.split()[2].startswith('N')]
    assert len(form) == 4 and form[1] == form[2], form
    form = form[1]
    assert a[11] == count and c[11] == count and yes == 'B73', (yes, a[11], c[11])
    new, n = ssa(['$c8 = constant 8 -> T0', '$a8 = int.compare %s $c8 -> T6 [1]' % form, '$z8 = int.zero.extend $a8 -> T0',
                  '$c9 = constant 9 -> T0', '$a9 = int.compare %s $c9 -> T6 [1]' % form, '$z9 = int.zero.extend $a9 -> T0',
                  '$c10 = constant 10 -> T0', '$a10 = int.compare %s $c10 -> T6 [1]' % form, '$z10 = int.zero.extend $a10 -> T0',
                  '$o1 = bit.or $z8 $z9 -> T0', '$o2 = bit.or $o1 $z10 -> T0', '$m = constant %d -> T0' % MANY,
                  '$w = mul.wrap $o2 $m -> T0', '$s = add.wrap %s $w -> T0' % count], 90000)
    a[11] = n['$s']
    out['B72'] = b[:-1] + new + ['cbr %s %s(%s) %s(%s)' % (cond, yes, ','.join(a), no, ','.join(c))]
    # block 48: more than one machine result is rejected for the entry (depth 0), a legacy target, or with an aggregate
    b = out['B48']
    cond, yes, a, no, c = edges(b[-1])
    p = params(b)
    count, bad, pg, gm = p[11], p[12], p[4], p[6]
    assert any(l.endswith('int.compare N2494 %s -> T6 [3]' % count) for l in b), 'block 48 moved'
    new, n = ssa(['$od = constant %d -> T0' % (DEPTH * 8), '$dep = checked.load.bits.le %s $od %s -> T0,T3 [8,1]' % (pg, gm),
                  '$ow = constant %d -> T0' % (LEGACY * 8), '$leg = checked.load.bits.le %s $ow $dep.R1 -> T0,T3 [8,1]' % pg,
                  '$low = constant %d -> T0' % (MANY - 1), '$n = bit.and %s $low -> T0' % count,
                  '$one = constant 1 -> T0', '$multi = int.compare $one $n -> T6 [3]', '$zm = int.zero.extend $multi -> T0',
                  '$agg = int.compare $low %s -> T6 [3]' % count, '$za = int.zero.extend $agg -> T0',
                  '$zero = constant 0 -> T0', '$top = int.compare $dep $zero -> T6 [1]', '$zt = int.zero.extend $top -> T0',
                  '$old = int.compare $leg $zero -> T6 [2]', '$zo = int.zero.extend $old -> T0',
                  '$y1 = bit.or $za $zt -> T0', '$y = bit.or $y1 $zo -> T0', '$r = bit.and $zm $y -> T0',
                  '$isbad = int.compare %s $zero -> T6 [2]' % bad, '$zb = int.zero.extend $isbad -> T0',
                  '$t = bit.or $r $zb -> T0', '$c = int.compare $t $zero -> T6 [2]'], 90100)
    mem = n['$leg'] + '.R1'
    a = [mem if x == gm else x for x in a]; c = [mem if x == gm else x for x in c]
    out['B48'] = [b[0]] + new + ['cbr %s %s(%s) %s(%s)' % (n['$c'], yes, ','.join(a), no, ','.join(c))]
    return join('wasm_walk', head, out, types, order)

def memory(text):
    head, out, types, order = blocks(text)
    b = out['B539']
    p = params(b)
    assert b[-1].startswith('br B540('), b[-1]
    args = b[-1][len('br B540('):-1].split(',')
    views = {p[i]: 'N90000.R%d' % i for i in range(1, 7)}
    ren = lambda s: re.sub(r'\bP\d+\b', lambda m: views.get(m.group(0), m.group(0)), s)
    call = 'N90000 call.direct entity=@wasm_set_extra_results P0 %s -> T0,T1,T2,T3,T4,T5,T3' % ' '.join(p[1:7])
    fail = out['B550']
    assert len(params(fail)) == 16 and fail[1].endswith('constant 4294967295 -> T0') and fail[2].startswith('ret '), fail
    out['B539'] = [b[0], call] + [ren(l) for l in b[1:-1]] + [
        'N90001 constant 4294967295 -> T0', 'N90002 int.compare N90000 N90001 -> T6 [2]',
        'cbr N90002 B540(%s) B550(%s)' % (ren(','.join(args)), ','.join([p[0]] + ['N90000.R%d' % i for i in range(1, 6)]
                                                             + [ren(args[6])] + ['N90001'] * 9))]  # args[6]: gm after the loads
    return join('wasm_memory', head, out, types, order)

def terminator(text):
    """ret pushes every value that is not a proof (it stopped after the first one)."""
    head, out, types, order = blocks(text)
    b = out['B4']
    cond, yes, a, no, c = edges(b[-1])
    proof_free = [l.split()[0] for l in b if re.match(r'N\d+ int\.compare N\d+ N\d+ -> T6 \[1\]$', l)][-1]
    first = [l for l in b if l.startswith(cond + ' ')]
    assert len(first) == 1 and ' int.compare ' in first[0] and yes == 'B6', (cond, first)
    both = [l for l in b if re.match(r'N\d+ bit\.and ', l)]
    wide = [l.split()[0] for l in b if re.match(r'N\d+ int\.zero\.extend %s -> T0$' % proof_free, l)]
    assert len(wide) == 1 and len([l for l in both if wide[0] in l.split()]) == 1, (proof_free, wide, both)
    out['B4'] = b[:-1] + ['cbr %s %s(%s) %s(%s)' % (proof_free, yes, ','.join(a), no, ','.join(c))]
    return join('wasm_terminator', head, out, types, order)

def step(src, outstore, work):
    root, handles = listing(src, work)
    h = {k: find(handles, v) for k, v in MORE.items()}
    w = walk(view(src, h['walk'], work))
    m = memory(view(src, h['memory'], work))
    t = terminator(view(src, h['terminator'], work))
    batch = ['R ' + root, h['walk'], extra_results(h).emit().rstrip('\n'), w.rstrip('\n'), m.rstrip('\n'), t.rstrip('\n'),
             'replace %s @wasm_walk' % h['walk'], 'replace %s @wasm_memory' % h['memory'],
             'replace %s @wasm_terminator' % h['terminator']]
    open(work + '/03-multivalue.batch', 'w').write('\n'.join(batch) + '\n')
    xaxc('edit', src, work + '/03-multivalue.batch', outstore)

if __name__ == '__main__':
    src, outstore, work = sys.argv[1:4]
    os.makedirs(work, exist_ok=True)
    step(src, outstore, work)

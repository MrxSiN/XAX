# scratch generator: batch 06, xax-host-v1 memory (commit, reserve, free) on the wasm family via memory.grow
# (never committed). usage: python3 gen5.py <driver in> <driver out> <batchdir>
import os, re, sys
sys.path.insert(0, '/tmp/claude-0/s/814335570761/scratchpad/w-bounds')
sys.path.insert(0, '/tmp/claude-0/s/814335570761/scratchpad/k-wasm')
from gen import CIDS, NONE, WA, D, G, DP, GP, TYPE_BODY, xaxc, listing, find, view
from gen2 import blocks, join, params
from gen4 import helper, VIEWS, NODE, IDS
from xv import Fn

MORE = {'imports': '059cee1f4cf0b567',  # collects the foreign imports and checks their ABI
        'memory': '629070a2f655a294'}   # memory and call node emitter (as batch 05 leaves it)
IMPIDX = 29360341
ALLOC, FREE = NONE - 1, NONE - 2        # IMPIDX marks of the two owned shapes (an import index is a small number)
BITS64 = bytes.fromhex('8c19ff215f417b48484c90f25f7bbb2482d1efe6743c38f9f5fefe7b48684b52')
MEMORY = bytes.fromhex('2b2704e5644b2a600cc1c05f91f133f54c03637cddb3aaf658a635fff068bd0a')
HEAD = b'foreign-function-v1' + bytes([11]) + b'xax-host-v1'

def bytes_are():
    """1 when d[pos .. pos+n) are the n low bytes of word, least significant first (n <= 8)."""
    f = Fn('wasm_bytes_are', [('pos', 'u64'), ('word', 'u64'), ('n', 'u64')] + DP + GP, ['u64'] + D + G, [('i', 'u64')])
    f.set('i', 0)
    f.br('loop')
    f.block('loop')
    f.cbr(f.cmp('i', 'n', 3), 'one', 'yes')
    f.block('one')
    f.cbr(f.cmp(f.load('d', f.add('pos', 'i')), f.band('word', 255), 1), 'next', 'no')
    f.block('next')
    f.set('word', f.udiv('word', 256))
    f.set('i', f.add('i', 1))
    f.br('loop')
    f.block('yes'); f.ret(1, *VIEWS)
    f.block('no'); f.ret(0, *VIEWS)
    return f

def classify():
    """Kind of an xax-host-v1 declaration the wasm family owns: 1 commit or reserve, 2 free, 0 any other; an owned
    declaration is marked in the import index table instead of becoming an import."""
    names = ('kind', 'p', 'end', 'b', 'a', 's', 'm', 'ok')
    f = Fn('wasm_host_memory', [('decl', 'u64')] + DP + GP, ['u64'] + D + G, [(n, 'u64') for n in names])
    count = [0]
    def label(stem):
        count[0] += 1
        return '%s%d' % (stem, count[0])
    def need(condition):
        nxt = label('ok')
        f.cbr(condition, nxt, 'no')
        f.block(nxt)
    def literal(data):
        for i in range(0, len(data), 8):
            chunk = data[i:i + 8]
            helper(f, '@wasm_bytes_are', ['p', int.from_bytes(chunk, 'little'), len(chunk)], save='ok')
            need(f.cmp('ok', 1, 1))
            f.set('p', f.add('p', len(chunk)))
    def byte(value):
        need(f.cmp(f.load('d', 'p'), value, 1))
        f.set('p', f.add('p', 1))
    for n in names:
        f.set(n, 0)
    f.set('p', f.load('g', f.add(f.load('g', TYPE_BODY), 'decl')))
    f.set('b', f.load('d', 'p'))
    f.cbr(f.cmp('b', 128, 3), 'short', 'long')
    f.block('short')
    f.set('p', f.add('p', 1))
    f.set('end', f.add('p', 'b'))
    f.br('head')
    f.block('long')
    f.set('a', f.load('d', f.add('p', 1)))
    f.cbr(f.cmp('a', 128, 3), 'two', 'no')
    f.block('two')
    f.set('p', f.add('p', 2))
    f.set('end', f.add('p', f.add(f.band('b', 127), f.mul('a', 128))))
    f.br('head')
    f.block('head')
    literal(HEAD)
    f.set('b', f.load('d', 'p'))                       # library: any name, as on x86-64
    need(f.cmp('b', 128, 3))
    f.set('p', f.add(f.add('p', 1), 'b'))
    f.set('b', f.load('d', 'p'))                       # member name
    f.set('p', f.add('p', 1))
    f.cbr(f.cmp('b', 6, 1), 'commit', 'other1')
    f.block('commit')
    literal(b'commit'); f.br('alloc')
    f.block('other1')
    f.cbr(f.cmp('b', 7, 1), 'reserve', 'other2')
    f.block('reserve')
    literal(b'reserve'); f.br('alloc')
    f.block('other2')
    f.cbr(f.cmp('b', 4, 1), 'free', 'no')
    f.block('free')
    literal(b'free')
    byte(3)                                            # (pointer, view, memory)
    f.set('p', f.add('p', 64))
    literal(MEMORY)
    byte(2)                                            # -> (bits64, memory)
    literal(BITS64)
    literal(MEMORY)
    literal(bytes([2, 0, 1]))                          # deallocator contract only
    f.set('kind', 2)
    f.br('tail')
    f.block('alloc')
    byte(2)                                            # (bits64 size, memory)
    literal(BITS64)
    literal(MEMORY)
    byte(3)                                            # -> (pointer, owner, memory)
    f.set('p', f.add('p', 64))
    literal(MEMORY)
    literal(bytes([1, 1, 0, 0, 1]))                    # allocator contract: size input 0, pointer 0, owner 1
    f.set('a', 0); f.set('s', 0); f.set('m', 1)
    f.br('digit')
    f.block('digit')                                   # alignment (uleb, at most three bytes)
    need(f.cmp('s', 3, 3))
    f.set('b', f.load('d', 'p'))
    f.set('a', f.add('a', f.mul(f.band('b', 127), 'm')))
    f.set('m', f.mul('m', 128))
    f.set('s', f.add('s', 1))
    f.set('p', f.add('p', 1))
    f.cbr(f.cmp('b', 128, 3), 'aligned', 'digit')
    f.block('aligned')
    need(f.cmp('a', 65537, 3))                         # memory.grow returns 64 KiB aligned blocks
    need(f.cmp(f.load('d', 'p'), 2, 3))                # zeroed: grown pages are zero either way
    f.set('p', f.add('p', 1))
    f.set('kind', 1)
    f.br('tail')
    f.block('tail')
    need(f.cmp('p', 'end', 1))
    f.store('g', f.add(f.load('g', IMPIDX), 'decl'), f.sub(NONE, 'kind'))
    f.ret('kind', *VIEWS)
    f.block('no'); f.ret(0, *VIEWS)
    return f

def call(h):
    """Emits an owned xax-host-v1 call: 0 the declaration is an ordinary import, 1 emitted, NONE failed."""
    names = ('imp', 'row', 'x', 'r', 's')
    f = Fn('wasm_host_memory_call', [('node', 'u64'), ('decl', 'u64')] + DP + GP, ['u64'] + D + G, [(n, 'u64') for n in names])
    count = [0]
    def emit(name, *args):
        helper(f, h[name], args, save='s')
        count[0] += 1
        lab = 'ok%d' % count[0]
        f.cbr(f.cmp('s', NONE, 1), 'fail', lab)
        f.block(lab)
    def out(*data):
        for b in data:
            emit('emit_byte', b)
    for n in names:
        f.set(n, 0)
    f.set('imp', f.load('g', f.add(f.load('g', IMPIDX), 'decl')))
    f.cbr(f.cmp('imp', ALLOC, 1), 'alloc', 'other')
    f.block('other')
    f.cbr(f.cmp('imp', FREE, 1), 'free', 'import')
    f.block('import'); f.ret(0, *VIEWS)
    f.block('free')
    out(0x1A, 0x42, 0x00)                              # drop the pointer; i64.const 0 (success)
    f.ret(1, *VIEWS)
    f.block('alloc')
    f.set('row', f.add(f.load('g', NODE), f.mul('node', 10)))
    f.set('x', f.load('g', f.add(f.load('g', IDS), f.load('g', f.add('row', 1)))))
    f.set('r', f.load('g', f.add('row', 6)))
    out(0x1A)                                          # the pushed size; it is read from its local below
    emit('local_get', 'x')
    out(0x42, 0xFF, 0xFF, 0xFF, 0xFF, 0x0F, 0x56)      # i64.const 2^32-1; i64.gt_u
    emit('local_get', 'x')
    out(0x50, 0x72)                                    # i64.eqz; i32.or
    out(0x04, 0x7F, 0x41, 0x00, 0x05)                  # if (result i32) i32.const 0 else
    emit('local_get', 'x')
    out(0xA7, 0x41, 0x10, 0x76)                        # pages = (size >>> 16)
    emit('local_get', 'x')
    out(0xA7, 0x41, 0xFF, 0xFF, 0x03, 0x71, 0x41, 0x00, 0x47, 0x6A)   # + ((size & 65535) != 0)
    out(0x40, 0x00)                                    # memory.grow
    emit('local_set', 'r')
    emit('local_get', 'r')
    out(0x41, 0x7F, 0x46, 0x04, 0x7F, 0x41, 0x00, 0x05)   # -1 (refused) ? 0 :
    emit('local_get', 'r')
    out(0x41, 0x10, 0x74, 0x0B, 0x0B)                  # old pages << 16
    f.ret(1, *VIEWS)
    f.block('fail'); f.ret(NONE, *VIEWS)
    return f

def renamed(lines, label, base):
    """The block `lines` as block `label` with parameter numbers from base."""
    ps = params(lines)
    m = {p: 'P%d' % (base + i) for i, p in enumerate(ps)}
    sub = lambda l: re.sub(r'\bP\d+\b', lambda x: m.get(x.group(0), x.group(0)), l)
    return [sub(label + lines[0][lines[0].index('('):])] + [sub(l) for l in lines[1:]]

def header(label, types, base):
    return '%s(%s)' % (label, ','.join('P%d:%s' % (base + i, t) for i, t in enumerate(types)))

def types_of(line):
    return [x.split(':')[1] for x in line[line.index('(') + 1:-1].split(',')]

def next_param(out):
    return 1 + max(int(p[1:]) for b in out for p in params(out[b]))

def imports(text):
    head, out, types, order = blocks(text)
    b = out['B96']
    p = params(b)
    ty = types_of(b[0])
    assert len(p) == 29 and len(params(out['B122'])) == 29 and b[-1].startswith('br B98('), 'block 96 moved'
    assert any(' constant 29360341 -> ' in l for l in out['B119']) and ('add.wrap' in ' '.join(out['B119'])), 'block 119 moved'
    decl = params(out['B119'])[20]
    assert any(re.match(r'N\d+ add\.wrap N\d+ %s -> ' % decl, l) for l in out['B119']), 'declaration index moved'
    base = next_param(out)
    mis, own = 'B%d' % len(order), 'B%d' % (len(order) + 1)
    views = ['N90000.R%d' % i for i in range(1, 7)]
    args = ','.join(views + p[6:])
    out['B96'] = [b[0], 'N90000 call.direct entity=@wasm_host_memory %s %s -> T5,T0,T1,T2,T3,T4,T2' % (p[20], ' '.join(p[:6])),
                  'N90001 constant 0 -> T5', 'N90002 int.compare N90000 N90001 -> T6 [1]',
                  'cbr N90002 %s(%s) %s(%s)' % (mis, args, own, args)]
    old = renamed([b[0]] + b[1:], mis, base)
    out[mis] = old
    q = base + len(p)
    out[own] = [header(own, ty, q), 'br B122(%s)' % ','.join('P%d' % (q + i) for i in range(len(p)))]
    order += [mis, own]
    return join('wasm_imports', head, out, types, order)

def memory(text):
    head, out, types, order = blocks(text)
    marked = [x for x in order if any(' constant %d -> ' % IMPIDX in l for l in out[x])]
    assert marked == ['B520'], marked
    b = out['B516']
    p = params(b)
    ty = types_of(b[0])
    assert len(p) == 13 and len(params(out['B539'])) == 13 and any(' constant 16 -> ' in l for l in b), 'block 516 moved'
    assert out['B523'][-1].startswith('br B539('), 'block 523 moved'
    assert params(out['B520'])[12] in re.search(r'N\d+ add\.wrap N\d+ (P\d+) ', ' '.join(out['B520'])).group(1), 'declaration moved'
    base = next_param(out)
    n = len(order)
    orig, mine, bad, good = ('B%d' % (n + i) for i in range(4))
    views = ['N90000.R%d' % i for i in range(1, 7)]
    args = ','.join([p[0]] + views + p[7:])
    out['B516'] = [b[0], 'N90000 call.direct entity=@wasm_host_memory_call %s %s %s -> T0,T1,T2,T3,T4,T5,T3' % (p[0], p[12], ' '.join(p[1:7])),
                   'N90001 constant 0 -> T0', 'N90002 int.compare N90000 N90001 -> T6 [1]',
                   'cbr N90002 %s(%s) %s(%s,N90000)' % (orig, args, mine, args)]
    out[orig] = renamed(b, orig, base)
    q = base + 13
    r = ['P%d' % (q + i) for i in range(14)]
    out[mine] = [header(mine, ty + ['T0'], q), 'N90003 constant 4294967295 -> T0', 'N90004 int.compare %s N90003 -> T6 [1]' % r[13],
                 'cbr N90004 %s(%s) %s(%s)' % (bad, ','.join(r[:13]), good, ','.join(r[:13]))]
    q += 14
    r = ['P%d' % (q + i) for i in range(13)]
    out[bad] = [header(bad, ty, q), 'N90005 constant 4294967295 -> T0', 'ret N90005 %s' % ' '.join(r[1:7])]
    q += 13
    out[good] = [header(good, ty, q), 'br B539(%s)' % ','.join('P%d' % (q + i) for i in range(13))]
    order += [orig, mine, bad, good]
    return join('wasm_memory_host', head, out, types, order)

def step(src, outstore, work):
    root, handles = listing(src, work)
    h = {k: find(handles, CIDS[k]) for k in ('local_get', 'local_set', 'emit_byte')}
    h['imports'] = find(handles, MORE['imports'])
    emitters = []
    for c, f in handles.items():
        if c.startswith(os.environ.get('MEMCID', '629070a2f655a294')):
            emitters.append(f)
    assert len(emitters) == 1, 'memory emitter'
    h['memory'] = emitters[0]
    i = imports(view(src, h['imports'], work))
    m = memory(view(src, h['memory'], work))
    batch = ['R ' + root, h['imports'], bytes_are().emit().rstrip('\n'), classify().emit().rstrip('\n'),
             call(h).emit().rstrip('\n'), i.rstrip('\n'), m.rstrip('\n'),
             'replace %s @wasm_imports' % h['imports'], 'replace %s @wasm_memory_host' % h['memory']]
    open(work + '/06-host-memory.batch', 'w').write('\n'.join(batch) + '\n')
    xaxc('edit', src, work + '/06-host-memory.batch', outstore)

if __name__ == '__main__':
    src, outstore, work = sys.argv[1:4]
    os.makedirs(work, exist_ok=True)
    step(src, outstore, work)

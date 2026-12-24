# scratch generator of the wasm lowering batches (input construction only; never committed)
# usage: python3 -I gen.py <driver in> <driver out> <batchdir>
# Step 1: rotate.right (operation 63) in the Wasm lowering. Adds @wasm_rotate and replaces the node dispatcher so that
# its unhandled fall-through calls it. Functions are found by CID in the input's listing.
import os, subprocess, sys
sys.path.insert(0, '/tmp/claude-0/s/814335570761/scratchpad/w-bounds')
from xv import Fn
SEED = '/home/user/XAX/compiler/bootstrap/seed/xaxc-linux-x86_64'
NONE = 4294967295
CIDS = {  # function CID prefixes in the input driver
    'dispatch': 'cc749bb48150eb07',   # wasm node dispatcher
    'emit_byte': '8399aca00640c4c6',  # one byte into the code buffer
    'local_set': '47a0b89715a7ac38',  # local.set of a value id
    'local_get': '82fe4d407bebd4e2',  # local.get of a value id
    'iconst': '262f562664718dbb',     # (value, is64): i32/i64.const
    'mask': 'b1b28219f87b7885',       # (width): truncate the top of stack
    'integer': '74ed82b06fdf46f4'}    # the integer emitter (read only, for the layout check)
D = ['pd', 'vd', 'mem']; G = ['pg', 'vg', 'mem']
DP = [('d', 'pd'), ('dv', 'vd'), ('dm', 'mem')]; GP = [('g', 'pg'), ('gv', 'vg'), ('gm', 'mem')]
WA = 29360320  # wasm state in the word view: BLK +5, NODE +6, VAL +8, IDS +9
TYPE_BODY = 29360129  # type index -> body position in the byte view

def rotate(h):
    f = Fn('wasm_rotate', [('node', 'u64')] + DP + GP, ['u64'] + D + G,
           [(n, 'u64') for n in ('row', 'op', 'x', 'r', 'k', 'w', 'wide')])
    def call(name, *args):
        s = f.call(h[name], list(args) + ['d', 'dv', 'dm', 'g', 'gv', 'gm'], ['u64'] + D + G)
        for i, n in enumerate(('d', 'dv', 'dm', 'g', 'gv', 'gm')):
            f.set(n, s[i + 1])
        lab = 'ok%d' % len(f.blocks)
        f.cbr(f.cmp(s[0], NONE, 1), 'fail', lab)
        f.block(lab)
    for n in ('row', 'op', 'x', 'r', 'k', 'w', 'wide'):
        f.set(n, 0)
    nodes = f.load('g', WA + 6)
    f.set('row', f.add(nodes, f.mul('node', 10)))
    f.set('op', f.load('g', 'row'))
    f.cbr(f.cmp('op', 63, 1), 'ours', 'other')
    f.block('ours')
    ids = f.load('g', WA + 9)
    f.set('x', f.load('g', f.add(ids, f.load('g', f.add('row', 1)))))
    f.set('k', f.load('d', f.add(f.load('g', f.add('row', 4)), 1)))
    f.set('r', f.load('g', f.add('row', 6)))
    vals = f.load('g', WA + 8)
    ty = f.load('g', f.add(vals, f.mul('r', 9)))
    bodies = f.load('g', TYPE_BODY)
    body = f.load('g', f.add(bodies, ty))
    f.set('w', f.load('d', f.add(body, 1)))
    f.cbr(f.cmp(f.band(f.lt(0, 'w'), f.lt('w', 65)), 0, 2), 'sized', 'fail')
    f.block('sized')
    f.set('wide', f.lt(32, 'w'))
    f.cbr(f.cmp(f.add(f.eq('w', 32), f.eq('w', 64)), 0, 2), 'native', 'narrow')
    f.block('native')
    call('local_get', 'x')
    call('iconst', 'k', 'wide')
    call('emit_byte', f.add(120, f.mul('wide', 18)))           # i32.rotr 0x78, i64.rotr 0x8A
    f.br('store')
    f.block('narrow')
    call('local_get', 'x')
    f.cbr(f.cmp('k', 0, 1), 'store', 'split')
    f.block('split')
    call('iconst', 'k', 'wide')
    call('emit_byte', f.add(118, f.mul('wide', 18)))           # shr_u 0x76, 0x88
    call('local_get', 'x')
    call('iconst', f.sub('w', 'k'), 'wide')
    call('emit_byte', f.add(116, f.mul('wide', 18)))           # shl 0x74, 0x86
    call('emit_byte', f.add(114, f.mul('wide', 18)))           # or 0x72, 0x84
    call('mask', 'w')
    f.br('store')
    f.block('store')
    call('local_set', 'r')
    f.ret(1, 'd', 'dv', 'dm', 'g', 'gv', 'gm')
    f.block('other'); f.ret(0, 'd', 'dv', 'dm', 'g', 'gv', 'gm')
    f.block('fail'); f.ret(NONE, 'd', 'dv', 'dm', 'g', 'gv', 'gm')
    return f

def dispatch_with_rotate(view):
    """The dispatcher's view with its final fall-through calling @wasm_rotate (0 stays a decline)."""
    lines = view.rstrip('\n').split('\n')
    body = lines[2:]
    types = [l for l in body if l.startswith('T')]
    code = [l for l in body if not l.startswith('T')]
    tail = code[-2:]
    assert tail[0].endswith('constant 4294967295 -> T0') and tail[1].startswith('ret '), tail
    name = tail[0].split()[0]
    n = int(name[1:])
    head = code[-3]
    assert head.startswith('B'), head
    params = [p.split(':')[0] for p in head[head.index('(') + 1:-1].split(',')]
    def nn(k): return 'N%d' % (n + k)
    new = ['%s call.direct entity=@wasm_rotate %s -> T0,T1,T2,T3,T4,T5,T3' % (nn(0), ' '.join(params)),
           '%s constant 0 -> T0' % nn(1),
           '%s int.compare %s %s -> T6 [1]' % (nn(2), nn(0), nn(1)),
           '%s int.zero.extend %s -> T0' % (nn(3), nn(2)),
           '%s constant 4294967295 -> T0' % nn(4),
           '%s mul.wrap %s %s -> T0' % (nn(5), nn(3), nn(4)),
           '%s add.wrap %s %s -> T0' % (nn(6), nn(0), nn(5)),
           'ret %s %s' % (nn(6), ' '.join('%s.R%d' % (nn(0), i) for i in range(1, 7)))]
    return 'define @wasm_dispatch\n' + '\n'.join(code[:-2] + new + types) + '\nend\n'

def xaxc(*a):
    r = subprocess.run([SEED, *a], capture_output=True)
    if r.returncode:
        sys.exit('xaxc %s: %d %s' % (a[0], r.returncode, r.stderr.decode(errors='replace') or r.stdout[:400]))

def listing(store, work):
    open(work + '/empty.sel', 'w').close()
    xaxc('edit', store, work + '/empty.sel', work + '/list.txt')
    lines = open(work + '/list.txt').read().split('\n')
    return lines[0].split()[1], {p[1]: p[0] for p in (l.split() for l in lines[1:]) if len(p) >= 2 and p[0].startswith('F')}

def find(handles, prefix):
    hits = [h for c, h in handles.items() if c.startswith(prefix)]
    assert len(hits) == 1, (prefix, hits)
    return hits[0]

def view(store, handle, work):
    open(work + '/one.sel', 'w').write(handle + '\n')
    xaxc('edit', store, work + '/one.sel', work + '/view.txt')
    return open(work + '/view.txt').read()

def step1(src, out, work):
    root, handles = listing(src, work)
    h = {k: find(handles, v) for k, v in CIDS.items()}
    main = h['dispatch']
    text = view(src, main, work)
    # the hard-coded state words and type table must still be the ones the integer emitter reads
    seen = view(src, h['integer'], work)
    for word in (WA + 6, WA + 8, WA + 9, TYPE_BODY):
        assert ' constant %d ' % word in seen, ('layout moved', word)
    batch = ['R ' + root, main, rotate(h).emit().rstrip('\n'), dispatch_with_rotate(text).rstrip('\n'),
             'replace %s @wasm_dispatch' % main]
    open(work + '/01-rotate.batch', 'w').write('\n'.join(batch) + '\n')
    xaxc('edit', src, work + '/01-rotate.batch', out)

if __name__ == '__main__':
    src, out, work = sys.argv[1:4]
    os.makedirs(work, exist_ok=True)
    step1(src, out, work)

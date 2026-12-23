#!/usr/bin/env python3
# scratch: build slice7-checked.batch files for the native oracle from native views of the current store.
import re, subprocess, sys, shutil
sys.path.insert(0, '/tmp/claude-0/s/057629755247/scratchpad/a349')
from gen_oracle import function
W = '/tmp/claude-0/s/057629755247/scratchpad/a349'
SEED = W + '/seed'

def run(*a):
    p = subprocess.run(a, capture_output=True)
    if p.returncode:
        subprocess.run([SEED, 'edit', a[2], a[4], W + '/o/rej'])
        sys.exit('%s -> %d\n%s' % (a[1:], p.returncode, open(W + '/o/rej').read()[:600]))

def views(store):
    open(W + '/empty', 'w').close()
    run(SEED, 'edit', store, W + '/empty', W + '/o/list')
    lines = open(W + '/o/list').read().split('\n')
    out = {}
    for l in lines[1:]:
        if l.startswith('F'):
            f = l.split()[0]
            open(W + '/o/sel', 'w').write(f)
            run(SEED, 'edit', store, W + '/o/sel', W + '/o/view')
            out[f] = open(W + '/o/view').read()
    return lines[0], out

def body_of(view):
    return view.rstrip('\n').split('\n')[2:]

def renumber(lines):
    order = {}
    for l in lines:
        m = re.match(r'(N(?:X)?\d+) ', l)
        if m: order[m[1]] = 'N%d' % len(order)
    return [re.sub(r'(?<![\w@])NX?\d+', lambda m: order[m[0]], l) for l in lines]

def define(name, lines):
    return 'define @%s\n%s\nend\n' % (name, '\n'.join(renumber(lines)))

def find(lines, pattern):
    hits = [(i, m) for i, l in enumerate(lines) if (m := re.match(pattern, l))]
    assert hits, pattern
    return hits

def token_sub(line, old, new):
    return re.sub(r'(?<![\w.])%s(?![\w.])' % re.escape(old), new, line)

def one_of(vs, pred, what):
    hits = [f for f, v in vs.items() if pred(v)]
    assert len(hits) == 1, (what, hits)
    return hits[0]

def const(lines, value):
    return [m[1] for _, m in find(lines, r'(N\d+) constant %d ->' % value)]

def f60(vs):
    f = one_of(vs, lambda v: ' udiv ' in v and ' bit.xor ' in v and ' constant 63 ' in v and ' constant 72 ' in v and ' urem ' in v, 'F60')
    b = body_of(vs[f])
    # value: the masked sum of the candidates; flag: the division-by-zero bit returned by the last block
    i, m = find(b, r'(N\d+) bit\.and (N\d+) (N\d+) -> (T\d+)$')[-2]
    value, mask, t64 = m[1], m[3], m[4]
    j, mf = find(b, r'(N\d+) bit\.and (N\d+) (N\d+) -> (T\d+)$')[-2]
    k, mb = [h for h in find(b, r'br (B\d+)\(P\d+,P\d+,P\d+,(N\d+),N\d+\.R1,N\d+\.R2,(N\d+)\)')][-1]
    flag = mb[3]
    # operands: a and b of the wrapping add, and the operation number compared with 1
    _, ma = find(b, r'(N\d+) add\.wrap (\S+) (\S+) -> ')[-1] if False else (None, None)
    muls = {}
    for _, mm in find(b, r'(N\d+) mul\.wrap (\S+) (\S+) -> '):
        muls[mm[1]] = (mm[2], mm[3])
    _, xa = find(b, r'(N\d+) bit\.xor (\S+) (\S+) -> ')[0]
    a_, b_ = xa[2], xa[3]
    _, me = [h for h in find(b, r'(N\d+) int\.compare (N\d+) (N\d+) -> T\d+ \[1\]') if h[1][3] in const(b, 69)][-1]
    op = me[2]
    ck = ['NX0 call.direct entity=@ckv %s %s %s %s -> %s' % (op, a_, b_, mask, t64),
          'NX1 call.direct entity=@ckc %s %s %s %s -> %s' % (op, a_, b_, mask, t64),
          'NX2 add.wrap %s NX0 -> %s' % (value, t64),
          'NX3 add.wrap %s NX1 -> %s' % (flag, t64)]
    at = i + 1
    while at < len(b) and re.match(r'N\d+ (constant|int\.compare|int\.zero\.extend|bit\.or|bit\.and) ', b[at]):
        at += 1
    tail = [token_sub(token_sub(l, value, 'NX2'), flag, 'NX3') for l in b[at:]]
    lines = b[:at] + ck + tail
    return f, define('o_f60', lines), (op, a_, b_, mask, value, flag)

def widen_known(vs):
    f = one_of(vs, lambda v: re.search(r'N\d+ constant 56 -> T4\nN\d+ int\.compare N2 ', v) and ' constant 72 ' in v and ' constant 43 ' in v and v.count('bit.or') > 30, 'F0')
    b = body_of(vs[f])
    i, m = find(b, r'(N\d+) int\.compare (N\d+) (N\d+) -> (T\d+) \[2\]$')[0]
    chain, zero, u1 = m[2], m[3], m[4]
    _, m1 = find(b, r'(N\d+) int\.compare (N\d+) (N\d+) -> T\d+ \[1\]$')[0]
    op = m1[2]
    t64 = find(b, r'N\d+ constant 0 -> (T\d+)')[0][1][1]
    ins = ['NX0 constant 79 -> %s' % t64, 'NX1 constant 95 -> %s' % t64,
           'NX2 int.compare NX0 %s -> %s [4]' % (op, u1), 'NX3 int.compare %s NX1 -> %s [4]' % (op, u1),
           'NX4 int.zero.extend NX2 -> %s' % t64, 'NX5 int.zero.extend NX3 -> %s' % t64,
           'NX6 bit.and NX4 NX5 -> %s' % t64, 'NX7 bit.or %s NX6 -> %s' % (chain, t64)]
    lines = b[:i] + ins + [token_sub(b[i], chain, 'NX7')] + b[i + 1:]
    return f, define('o_f0', lines)

def dispatch(vs):
    f = one_of(vs, lambda v: re.search(r'N\d+ call\.direct entity=F\d+ P20 P21 P22 N58', v), 'F88')
    b = body_of(vs[f])
    i, m = find(b, r'(N\d+) mul\.wrap (N\d+) (N\d+) -> (T\d+)$')[0]
    mul, zx, two, t64 = m[1], m[2], m[3], m[4]
    _, mz = find(b, r'%s int\.zero\.extend (N\d+) ->' % zx)[0]
    _, mc = find(b, r'%s int\.compare (N\d+) (N\d+) -> (T\d+) ' % mz[1])[0]
    flag, u1 = mc[1], mc[3]
    ins = ['%s mul.wrap %s %s -> %s' % (mul, flag, two, t64), 'NX0 int.compare %s %s -> %s [1]' % (flag, two, u1),
           'NX1 int.zero.extend NX0 -> %s' % t64, 'NX3 constant 96 -> %s' % t64, 'NX4 mul.wrap NX1 NX3 -> %s' % t64,
           'NX2 add.wrap %s NX4 -> %s' % (mul, t64)]
    assert b[i + 1].startswith('ret %s ' % mul)
    lines = b[:i] + ins + [token_sub(b[i + 1], mul, 'NX2')] + b[i + 2:]
    return f, define('o_f88', lines)

def status(vs):
    f = one_of(vs, lambda v: '7365184424594793526' in v, 'wstatus')
    b = body_of(vs[f])
    i, m = find(b, r'cbr (N\d+) B2\(')[0] if False else find(b, r'cbr (N\d+) ')[1]
    cond = m[1]
    ci, mc = find(b, r'%s int\.compare (N\d+) (N\d+) -> (T\d+) \[1\]' % cond)[0]
    kind, two, u1 = mc[1], mc[2], mc[3]
    t64 = find(b, r'N\d+ constant 0 -> (T\d+)|N\d+ constant 1 -> (T\d+)')[0][1]
    t64 = t64[1] or t64[2]
    ins = ['NX0 constant 100 -> %s' % t64, 'NX1 int.compare %s NX0 -> %s [1]' % (kind, u1),
           'NX2 bit.or %s NX1 -> %s' % (cond, u1), 'NX3 int.zero.extend NX1 -> %s' % t64,
           'NX4 add.wrap %s NX3 -> %s' % (two, t64)]
    lines = b[:ci + 1] + ins
    rest = b[ci + 1:]
    assert rest[0].startswith('cbr %s ' % cond)
    lines.append(token_sub(rest[0], cond, 'NX2'))
    done = False
    for l in rest[1:]:
        mm = re.match(r'(N\d+) call\.direct (entity=\S+) (\S+) (\S+) (\S+) %s -> ' % two, l)
        if mm and not done:
            l = l.replace(' %s -> ' % two, ' NX4 -> '); done = True
        lines.append(l)
    assert done
    return f, define('o_status', lines)

def main(store, out):
    shutil.copy(store, out)
    batches = []
    def apply(text):
        path = '%s/o/slice7-%d.batch' % (W, len(batches))
        open(path, 'w').write(text)
        run(SEED, 'edit', out, path, out + '.next')
        shutil.move(out + '.next', out)
        batches.append(path)
    root, vs = views(out)
    f, text, info = f60(vs)
    print('F60', f, info)
    apply('%s\n%s\ndefine @ckv\n%sdefine @ckc\n%s%sreplace %s @o_f60\n' % (root, f, function('value'), function('code'), text, f))
    root, vs = views(out)
    # trap kinds: 2 "trap 02", 3 memory check, 4 decline, 5 float conversion; a flag of 2 from F60 becomes kind 100, "trap 03"
    f, text = dispatch(vs)
    print('F88', f)
    apply('%s\n%s\n%sreplace %s @o_f88\n' % (root, f, text, f))
    root, vs = views(out)
    f, text = widen_known(vs)
    print('F0', f)
    apply('%s\n%s\n%sreplace %s @o_f0\n' % (root, f, text, f))
    root, vs = views(out)
    f, text = status(vs)
    print('wstatus', f)
    apply('%s\n%s\n%sreplace %s @o_status\n' % (root, f, text, f))
    run(SEED, 'verify', out, out + '.rec')
    print('verified')

if __name__ == '__main__':
    main(*sys.argv[1:])

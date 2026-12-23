# scratch: run operations 79..95 on the changed native oracle and compare with the mathematical definition
import subprocess, sys, random
exec(open('/tmp/claude-0/s/057629755247/scratchpad/a349/mk.py').read())
W='/tmp/claude-0/s/057629755247/scratchpad/a349'
ORACLE = sys.argv[1]
def define(op, a, b, n):
    m = (1 << n) - 1; s = lambda v: v - (1 << n) if v >> (n - 1) else v
    lo, hi = -(1 << (n - 1)), (1 << (n - 1)) - 1
    if op >= 93: op = {93: 'add', 94: 'sub', 95: 'mul'}[op]; return (None, {'add': a + b, 'sub': a - b, 'mul': a * b}[op] & m)
    if op in (91, 92):
        if b == 0: return (2, None)
        x, y = s(a), s(b)
        q = abs(x) // abs(y) * (-1 if (x < 0) != (y < 0) else 1); r = x - q * y
        if op == 91:
            return (3, None) if q > hi else (None, q & m)
        return (None, r & m)
    kind = ('add', 'sub', 'mul')[((op - 79) // 2) if op <= 84 else ((op - 85) // 2)]
    signed = (op - 79) % 2 == 1 if op <= 84 else (op - 85) % 2 == 1
    x, y = (s(a), s(b)) if signed else (a, b)
    e = x + y if kind == 'add' else x - y if kind == 'sub' else x * y
    low, high = (lo, hi) if signed else (0, m)
    if low <= e <= high: return (None, e & m)
    if op <= 84: return (3, None)
    return (None, (high if e > high else low) & m)
def run(path, cid, a, b):
    p = subprocess.run([ORACLE, 'run', path, cid, str(a), str(b)], capture_output=True, text=True)
    return p.returncode, p.stdout.strip()
def edges(n):
    m = (1 << n) - 1; S = 1 << (n - 1)
    v = {0, 1, 2, 3, m, m - 1, S, (S + 1) & m, S - 1, (S - 2) & m, m >> (n // 2), (m >> (n // 2)) + 1 & m}
    rng = random.Random(n)
    v |= {rng.getrandbits(n) for _ in range(3)}
    return sorted(x & m for x in v)
total = bad = 0
widths = [int(x) for x in sys.argv[2].split(',')]
ops = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else range(79, 96)
B.update({w: bits_type(w) for w in widths})
for op in ops:
    for n in widths:
        f, objs = binop(Operation.UDIV, n)
        # build with an arbitrary operation number without the reference checker
        g = GraphBuilder(); bl = g.block(B[n], B[n])
        try:
            r = bl.op1(Operation.UDIV if False else op, (bl.params[0], bl.params[1]), B[n])
        except Exception as ex:
            sys.exit('builder %r' % ex)
        bl.ret(r); f = g.function((B[n], B[n]), (B[n],))
        path = '%s/diff/op%d_%d.xax' % (W, op, n)
        open(path, 'wb').write(store(f, g.objects.values(), x86_64_windows_pe_target()))
        vals = edges(n)
        for a in vals:
            for b in vals:
                trap, value = define(op, a, b, n)
                code, out = run(path, f.cid.hex(), a, b)
                want = (1, 'trap %02d' % trap) if trap else (0, str(value))
                total += 1
                if (code, out) != want:
                    bad += 1
                    if bad <= 12: print('MISMATCH op', op, 'w', n, 'a', a, 'b', b, 'want', want, 'got', (code, out))
    print('op', op, 'done; cases', total, 'mismatches', bad, flush=True)

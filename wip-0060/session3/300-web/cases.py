import sys, random, os, json
sys.path[:0]=['/home/user/wt/browser-workload/compiler/reference','/home/user/wt/browser-workload/compiler/src','/home/user/wt/browser-workload/compiler','/home/user/wt/browser-workload/compiler/tests']
from benchmarks.jsonmin import *
from benchmarks.jsonmin import benchmark_document, reference_jsonmin, CAPACITY
from test_jsonmin import CASES, _mutations
kind, d = sys.argv[1], sys.argv[2]
def inputs():
    if kind=='small':
        rng = random.Random(7)
        corpus = [benchmark_document(rng.randrange(50, 3000), seed=s) for s in range(12)]
        yield from CASES
        yield from corpus
        for doc in corpus:
            yield from _mutations(rng, doc, 12)
    elif kind=='large':
        big = benchmark_document(8 << 20)
        yield big
        yield big[:-7]
        yield big + b'x'
        yield b' ' * (CAPACITY - 1) + b'0'
        yield b' ' * (CAPACITY + 1)
        yield b'"' + b'a' * (3 << 20) + b'"'
        yield b'[' * 100000
if sys.argv[3]=='write':
    os.makedirs(d, exist_ok=True)
    for i, data in enumerate(inputs()):
        open(f'{d}/{i:04d}.in','wb').write(data)
    print(i+1, 'inputs')
else:
    res = json.load(open(f'{d}/results.json'))
    bad = 0; changed = 0; count = {0:0,1:0,2:0}; mem=set()
    for r in res['results']:
        n = r['name'][:-3]
        raw = open(f'{d}/{n}.in','rb').read()
        if not os.path.exists(f'{d}/{n}.out'):
            bad += 1; print('noout', n, len(raw), r['errors']); continue
        seen = open(f'{d}/{n}.seen','rb').read(); out = open(f'{d}/{n}.out','rb').read()
        changed += seen != raw
        status, stdout, stderr = reference_jsonmin(seen)
        want = stdout if status == 0 else stderr if status == 1 else b''
        count[status] += 1
        mem.add(r.get('memory'))
        if out != want or r['errors'] or not r['done']:
            bad += 1; print('BAD', n, len(raw), status, r['errors'][:2], r['done'], out[:80], want[:80])
    print('browser', res['version'], 'cases', len(res['results']), 'by status', count, 'input not representable as text', changed, 'crashed pages', res['crashed'], 'memory bytes', sorted(x for x in mem if x), 'BAD', bad)

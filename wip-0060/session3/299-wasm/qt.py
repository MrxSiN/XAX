import sys, re, subprocess, bisect, collections, pickle
comp, prog, dis = sys.argv[1:4]
calls = set()
for l in open(dis):
    m = re.match(r'\s*[0-9a-f]+:\tcall\s+(0x[0-9a-f]+)', l)
    if m: calls.add(int(m[1], 16))
starts = sorted(c for c in calls if 0x400000 <= c < 0x1c00000)
flt = ','.join('0x%x+1' % s for s in starts)
p = subprocess.Popen(['qemu-x86_64', '-d', 'exec,nochain', '-dfilter', flt, '-D', '/dev/stdout', comp, 'build', prog, 'mv/q.out', 'mv/q.prov'], stdout=subprocess.PIPE, text=True)
seq = []; ring = collections.deque(maxlen=3000); counts = collections.Counter(); first = []
for l in p.stdout:
    m = re.search(r'/([0-9a-f]{16})/', l)
    if not m: continue
    a = int(m[1], 16)
    if not counts[a]: first.append(a)
    counts[a] += 1; ring.append(a)
print(p.wait(), sum(counts.values()), len(first))
pickle.dump((first, list(ring), counts), open(prog + '.trace', 'wb'))

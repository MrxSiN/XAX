#!/usr/bin/env python3
# scratch: apply the typing batches to a scratch copy of the production driver store, callers before callees.
import re, subprocess, sys, shutil
sys.path.insert(0, '/tmp/claude-0/s/057629755247/scratchpad/a349')
from splice import splice
W = '/tmp/claude-0/s/057629755247/scratchpad/a349'
SEED = W + '/seed'
LO, HI = 79, 95

def run(*a):
    p = subprocess.run(a, capture_output=True)
    if p.returncode: sys.exit('%s -> %d %r' % (a, p.returncode, p.stdout[-300:]))

def listing(store):
    open(W + '/empty', 'w').close()
    run(SEED, 'edit', store, W + '/empty', W + '/b/list')
    lines = open(W + '/b/list').read().split('\n')
    return lines[0], {l.split()[1]: l.split()[0] for l in lines[1:] if l.startswith('F')}

def view(store, f):
    open(W + '/b/sel', 'w').write(f)
    run(SEED, 'edit', store, W + '/b/sel', W + '/b/view')
    return open(W + '/b/view').read()

CIDS = dict(l.split() for l in open(W + '/targets.txt'))
STEPS = [('F497', 'const'), ('F423', 'widen'), ('F338', 'const'), ('F193', 'const'), ('F518', 'widen'), ('F610', 'const'),
         ('F274', 'const'), ('F474', 'const')]

def sites(text, kind):
    lines = text.split('\n')
    nodes = {l.split(' ', 1)[0]: l.split(' ', 1)[1] for l in lines if re.match(r'N\d+ ', l)}
    out = []
    for n, t in nodes.items():
        m = re.match(r'int\.compare (\S+) (\S+) -> T\d+ \[(\d)\]$', t)
        if not m or m[2] not in nodes or not nodes[m[2]].startswith('constant '): continue
        k = nodes[m[2]].split()[1]
        x = nodes.get(m[1], '')
        if kind == 'const' and k == '78' and m[3] == '4':
            out.append(m[2])
        if kind == 'widen' and k in ('70', '78') and m[3] == '1' and x.startswith('checked.load'):
            out.append(n)
    return out

def main(store, out, first=0, last=len(STEPS)):
    shutil.copy(store, out)
    for index, (name, kind) in enumerate(STEPS[first:last], first):
        root, fs = listing(out)
        f = fs[CIDS[name]]
        text = view(out, f)
        found = sites(text, kind)
        assert found, name
        if kind == 'const':
            batch = '%s\n%s\n%s' % (root, f, ''.join('const %s %d\n' % (s, HI) for s in found))
        else:
            batch = '%s\n%s\n%sreplace %s @w%s\n' % (root, f, splice(text, found, 'w' + name, LO, HI), f, name)
        path = '%s/b/%02d-%s.batch' % (W, index, name)
        open(path, 'w').write(batch)
        run(SEED, 'edit', out, path, out + '.next')
        shutil.move(out + '.next', out)
        print(name, f, found, len(batch), flush=True)

if __name__ == '__main__':
    main(*sys.argv[1:3], *map(int, sys.argv[3:]))

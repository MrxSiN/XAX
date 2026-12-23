#!/usr/bin/env python3
# scratch generator: widen "x == K" nodes of a native xaxc view to "x == K or lo <= x <= hi", renumber, emit a define.
import re, sys

def parse_nodes(lines):
    return {m[1]: (i, m[2]) for i, l in enumerate(lines) if (m := re.match(r'(N(\d+)) (.*)', l)) for _ in [0]} if False else {
        l.split(' ', 1)[0]: (i, l.split(' ', 1)[1]) for i, l in enumerate(lines) if re.match(r'N\d+ ', l)}

def splice(view, sites, name, lo, hi):
    lines = view.rstrip('\n').split('\n')
    assert lines[0].startswith('R ') and lines[1].startswith('F')
    body = lines[2:]
    types = {l.split()[1]: l.split()[0] for l in body if re.match(r'T\d+ ', l)}
    u1 = types['bits1']
    u64 = types['bits64']
    nodes = parse_nodes(body)
    tmp = 0
    for site in sites:
        i, text = nodes[site]
        m = re.match(r'int\.compare (\S+) (\S+) -> (T\d+) \[1\]$', text)
        assert m, (site, text)
        x = m[1]
        k = nodes[m[2]][1]
        assert k.startswith('constant '), k
        new = ['NX%d' % (tmp + j) for j in range(11)]
        tmp += 11
        a, b, c, d, e, f, g, h, o, z, r = new
        ins = [f'{a} constant {lo} -> {u64}', f'{b} constant {hi} -> {u64}',
               f'{c} int.compare {a} {x} -> {u1} [4]', f'{d} int.compare {x} {b} -> {u1} [4]',
               f'{e} int.zero.extend {c} -> {u64}', f'{f} int.zero.extend {d} -> {u64}', f'{g} bit.and {e} {f} -> {u64}',
               f'{h} int.zero.extend {site} -> {u64}', f'{o} bit.or {h} {g} -> {u64}',
               f'{z} constant 0 -> {u64}', f'{r} int.compare {o} {z} -> {u1} [2]']
        at = next(j for j, l in enumerate(body) if l.startswith(site + ' '))
        rest = [re.sub(r'(?<![\w.])%s(?![\w.])' % site, r, l) for l in body[at + 1:]]
        body = body[:at + 1] + ins + rest
    # renumber nodes in order
    order = {}
    for l in body:
        mm = re.match(r'(N(?:X)?\d+) ', l)
        if mm:
            order[mm[1]] = 'N%d' % len(order)
    body = [re.sub(r'(?<![\w@])NX?\d+', lambda mm: order[mm[0]], l) for l in body]
    return 'define @%s\n%s\nend\n' % (name, '\n'.join(body))

if __name__ == '__main__':
    pass

import sys
b = open(sys.argv[1], 'rb').read()
def u(i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, i
T = {0x7f: 'i32', 0x7e: 'i64'}
i = 8; types = []; funcs = []
while i < len(b):
    sid = b[i]; n, i = u(i + 1); end = i + n
    if sid == 1:
        c, j = u(i)
        for _ in range(c):
            j += 1; np, j = u(j); ps = [T[x] for x in b[j:j+np]]; j += np; nr, j = u(j); rs = [T[x] for x in b[j:j+nr]]; j += nr
            types.append((ps, rs))
    elif sid == 3:
        c, j = u(i)
        for _ in range(c):
            t, j = u(j); funcs.append(t)
    elif sid == 10:
        c, j = u(i)
        for k in range(c):
            sz, j = u(j); stop = j + sz; nl, j = u(j); loc = []
            for _ in range(nl):
                m, j = u(j); loc.append((m, T[b[j]])); j += 1
            print('func', k, types[funcs[k]], 'locals', loc, 'at', j)
            if len(sys.argv) > 2 and int(sys.argv[2]) == k:
                print(b[j:stop].hex(' '))
            j = stop
    i = end

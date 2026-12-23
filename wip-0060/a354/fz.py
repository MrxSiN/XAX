import random, subprocess, collections, os
random.seed(354)
snap, prov = open("led.snap","rb").read(), open("led.prov","rb").read()
c = collections.Counter(); bad = []
for i in range(3000):
    which = i % 3
    s, p = bytearray(snap), bytearray(prov)
    if which == 2: t = p
    else: t = s
    for _ in range(random.choice((1,1,1,4,16))):
        at = random.randrange(len(t) if which != 1 else min(200, len(t)))
        t[at] = random.choice((0, 0x7f, 0x80, 0xff, random.randrange(256)))
    open("f.snap","wb").write(s); open("f.prov","wb").write(p)
    try: rc = subprocess.run(["./xc","f.snap","led","f.prov","f.rec"], timeout=20).returncode
    except subprocess.TimeoutExpired: rc = "timeout"
    c[(which, rc)] += 1
    if rc not in (0,1,3) and len(bad) < 3:
        bad.append((i, rc)); open(f"crash{i}.snap","wb").write(s); open(f"crash{i}.prov","wb").write(p)
print(sorted(c.items(), key=str), bad)

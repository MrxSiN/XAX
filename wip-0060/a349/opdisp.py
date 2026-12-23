# functions comparing against several operation numbers
import re,sys
cur=None; consts={}; hits={}
for line in open(sys.argv[1]):
    if line.startswith('==='):
        cur=line.split()[1]; consts={}; continue
    m=re.match(r'(N\d+) constant CONST:([0-9a-f]{16})', line)
    if m:
        consts[m[1]]=int.from_bytes(bytes.fromhex(m[2]),'little'); continue
    m=re.match(r'N\d+ int\.compare (\S+) (\S+) -> T\d+ \[(\d+)\]', line)
    if m and m[2] in consts and m[3] in ('1','2'):
        hits.setdefault(cur,[]).append(consts[m[2]])
want={int(a) for a in sys.argv[2].split(',')}
for f,v in hits.items():
    w=sorted(set(v)&want)
    if len(w)>=int(sys.argv[3]): print(f, len(v), w)

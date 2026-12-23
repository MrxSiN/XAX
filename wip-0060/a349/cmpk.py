import re,sys
want=set(map(int,sys.argv[2].split(',')))
cur=None; consts={}
for line in open(sys.argv[1]):
    if line.startswith('==='): cur=line.split()[1]; consts={}; continue
    m=re.match(r'(N\d+) constant CONST:([0-9a-f]{16})', line)
    if m: consts[m[1]]=int.from_bytes(bytes.fromhex(m[2]),'little'); continue
    m=re.match(r'(N\d+) int\.compare (\S+) (\S+) -> T\d+ \[(\d+)\]', line)
    if m and m[3] in consts and consts[m[3]] in want and m[4] not in ('1','2'):
        print(cur, line.strip(), consts[m[3]])

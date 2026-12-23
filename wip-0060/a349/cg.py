import re,sys,pickle,collections
cur=None; consts={}; calls=collections.defaultdict(list); opsets=collections.defaultdict(set); magic=collections.defaultdict(set); lines=collections.Counter(); sig={}
for line in open(sys.argv[1]):
    if line.startswith('==='):
        cur=line.split()[1]; consts={}; continue
    lines[cur]+=1
    if line.startswith('(') and cur not in sig: sig[cur]=line.strip()
    m=re.match(r'(N\d+) constant CONST:([0-9a-f]{16})', line)
    if m:
        v=int.from_bytes(bytes.fromhex(m[2]),'little'); consts[m[1]]=v; magic[cur].add(v); continue
    m=re.match(r'N\d+ int\.compare (\S+) (\S+) -> T\d+ \[(\d+)\]', line)
    if m and m[2] in consts and m[3] in ('1','2'):
        opsets[cur].add(consts[m[2]]); continue
    m=re.match(r'N\d+ call\.(direct|group_member|group\.member) (?:entity=(\S+))?', line)
    if m and m[2]: calls[cur].append(m[2])
pickle.dump((dict(calls),dict(opsets),dict(magic),lines,sig), open(sys.argv[2],'wb'))

# for each function, the or-chains of (x == k) comparisons: the operation classes
import re,sys
cur=None; consts={}; eq={}; ors={}; out={}
def flush():
    if cur is None: return
    used=set()
    for n,(a,b) in ors.items():
        used.add(a); used.add(b)
    def leaves(n):
        if n in ors: a,b=ors[n]; return leaves(a)+leaves(b)
        if n in eq: return [eq[n]]
        return []
    for n in ors:
        if n not in used:
            l=leaves(n)
            if l and len({s for s,_ in l})==1:
                ks=sorted(k for _,k in l)
                if set(ks)&{62,67,68,69,70} and len(ks)>1: out.setdefault(cur,[]).append((n,l[0][0],ks))
for line in open(sys.argv[1]):
    if line.startswith('==='):
        flush(); cur=line.split()[1]; consts={}; eq={}; ors={}; zx={}; continue
    m=re.match(r'(N\d+) constant CONST:([0-9a-f]{16})', line)
    if m: consts[m[1]]=int.from_bytes(bytes.fromhex(m[2]),'little'); continue
    m=re.match(r'(N\d+) int\.compare (\S+) (\S+) -> T\d+ \[1\]', line)
    if m and m[3] in consts: eq[m[1]]=(m[2],consts[m[3]]); continue
    m=re.match(r'(N\d+) int\.zero\.extend (\S+) ->', line)
    if m and m[2] in eq: eq[m[1]]=eq[m[2]]; continue
    m=re.match(r'(N\d+) bit\.or (\S+) (\S+) ->', line)
    if m: ors[m[1]]=(m[2],m[3])
flush()
for k,v in out.items():
    print(k, len(v), v[:6])

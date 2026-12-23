# dc.py <view> [from to]: view with constants inlined and the clamp+scale idiom folded as W[x]
import re,sys
L=open(sys.argv[1]).read().split('\n'); d={}
for l in L:
    m=re.match(r'^(N\d+) (\S+)(.*?) -> ',l)
    if m: d[m[1]]=(m[2],m[3].split())
sys.setrecursionlimit(100000)
use={}
def ex(v,dep=0):
    b=v.split('.')[0]
    if v!=b or b not in d or dep>14: return v
    op,a=d[b]
    if op=='constant': return a[0]
    if op=='bit.or' and a[0]==a[1]:
        o,x=d.get(a[0],('',[]))
        if o=='mul.wrap':
            o2,y=d.get(x[0],('',[]))
            if o2=='add.wrap' and ex(y[0]) in('1073741823',):
                z=d.get(y[1],('',[])); s=d.get(z[1][1] if z[1] else '',('',[]))
                if s[0]=='sub.wrap': return 'W['+ex(s[1][0],dep+1)+']'
    s={'add.wrap':'+','sub.wrap':'-','mul.wrap':'*','udiv':'/','urem':'%','bit.and':'&','bit.or':'|','bit.xor':'^'}.get(op)
    if s: return '('+ex(a[0],dep+1)+s+ex(a[1],dep+1)+')'
    if op=='int.zero.extend': return ex(a[0],dep+1)
    if op=='int.truncate': return 't('+ex(a[0],dep+1)+')'
    return v
def fold(e):
    e=re.sub(r'\(29360188\)','G',e); return e
for i,l in enumerate(L[2:]):
    m=re.match(r'^(N\d+) (\S+)(.*?) -> ',l)
    if m:
        op,a=m[2],m[3].split()
        if op.startswith('checked.load'): print(f"{m[1]} = {ex(a[1])}")
        elif op.startswith('checked.store'): print(f"{ex(a[1])} := {ex(a[2])}")
        elif op.startswith('int.compare'): print(f"{m[1]} cmp {ex(a[0])} {ex(a[1])} {l.split('[')[-1]}")
        elif op.startswith('call'): print(f"{m[1]} {a[0]}({', '.join(ex(x) for x in a[1:] )})")
    elif re.match(r'^(B\d+\(|br |cbr |ret|trap)',l):
        l=re.sub(r'(?<![\w.])N\d+(?![\w.])',lambda k:ex(k[0]),l); l=re.sub(r':T\d+','',l); print(l[:900])

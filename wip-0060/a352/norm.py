# compress a view: fold the clamp/address idiom into readable expressions (reading aid only)
import re,sys
L=open(sys.argv[1]).read().split('\n')
defs={};out=[]
def v(x):
    return defs.get(x,x)
for l in L:
    m=re.match(r'(N\d+) (\S+) (.*?)( -> .*)?$',l)
    if not m:
        l=re.sub(r'(?<![\w.])(N\d+)(?![\w.])',lambda mm:v(mm[1]),l)
        l=re.sub(r'\(P\d+:T\d+[^)]*\)','(..)',l) if l.startswith('B') else re.sub(r'\([PN\d,.R()w@\[\]+*<<>>& -]{60,}\)','(..)',l)
        out.append(l);continue
    n,op,args,ty=m[1],m[2],m[3],m[4] or ''
    a=args.split()
    if op=='constant': defs[n]=a[0];continue
    if op in('mul.wrap','add.wrap','sub.wrap','bit.or','bit.and','int.compare','int.zero.extend','udiv','urem','bit.xor','int.truncate','rotate.right'):
        A=[v(x) for x in a if not x.startswith('[')]
        p=re.search(r'\[(\d+)\]',l)
        sym={'mul.wrap':'*','add.wrap':'+','sub.wrap':'-','bit.or':'|','bit.and':'&','udiv':'/','urem':'%','bit.xor':'^','rotate.right':'ror'}
        if op in ('int.zero.extend','int.truncate'): defs[n]=A[0];continue
        if op=='int.compare':
            e=f"({A[0]} {{1:'==',2:'!=',3:'<',4:'<=',5:'>',6:'>='}}" 
            e=f"({A[0]} {dict([(1,'=='),(2,'!='),(3,'<'),(4,'<='),(5,'>'),(6,'>=')]).get(int(p[1]),'?'+p[1])} {A[1]})"
        else:
            x,y=A[0],A[1]
            if op=='bit.or' and x==y: e=x
            elif op=='mul.wrap' and y=='8': e=f'{x}<<3'
            else: e=f'({x}{sym[op]}{y})'
            # clamp idiom
            mm=re.match(r'^\(1073741823\+\(\((.+) < 1073741824\)\*\(\1-1073741823\)\)\)$',e)
            if mm: e=mm[1]
        if len(e)>80:
            out.append(f'  {n} = {e}');defs[n]=n
        else: defs[n]=e
        continue
    ar=' '.join(v(x) for x in a)
    out.append(f'{n} {op} {ar}{ty}')
print('\n'.join(out))

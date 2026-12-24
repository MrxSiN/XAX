# decompile a view into compact pseudo code (reading aid only)
import re,sys
W=29360320
N={0:'ON',1:'F',2:'G',3:'B',4:'ENTRY',5:'BLK',6:'NODE',7:'NV',8:'VAL',9:'IDS',10:'IFACE',11:'FUNCS',12:'NF',13:'FIDX',14:'ACT',15:'DONE',16:'REC',17:'STACK',18:'DEPTH',19:'CARR',20:'NCARR',21:'IMPIDX',22:'EVT',23:'EVL',24:'NEVT',25:'CURSOR',26:'LOC',27:'NLOC',28:'PC',29:'SCR',30:'CUR',31:'SIGS',32:'NSIGS',33:'TYIDX',34:'IMPTY',35:'SPAN',36:'EF',37:'THR',38:'KIND',40:'CODE',43:'BODIES',46:'MODULE',49:'PART',52:'PAGE'}
def main(path):
    L=open(path).read().split('\n')
    expr={};uses={};lines=[]
    for l in L:
        for r in re.findall(r'(?<![:\w])N(\d+)',l.split('->')[0].split(' ',1)[1] if l.startswith('N') else l):
            uses['N'+r]=uses.get('N'+r,0)+1
    def val(x):
        return expr.get(x,x)
    def isc(x):
        return re.fullmatch(r'\d+',x) is not None
    out=[]
    for l in L:
        if re.match(r'B\d+\(',l):
            m=re.match(r'(B\d+)\((.*)\)$',l)
            out.append(m.group(1)+'('+' '.join(p.split(':')[0] for p in m.group(2).split(',') if p)+')')
            continue
        m=re.match(r'(N\d+) (\S+)(.*?) -> (.*?)( \[(.*)\])?$',l)
        if not m:
            if l.startswith(('br','cbr','ret','trap')):
                l=re.sub(r'(N\d+(\.R\d+)?)',lambda z:val(z.group(1)),l)
                out.append('  '+l)
            continue
        name,op,rest,types,_,attr=m.groups()
        a=rest.split()
        ent=None
        if a and a[0].startswith('entity='): ent=a.pop(0)[7:]
        v=[val(x) for x in a]
        e=None
        if op=='constant':
            e=a[0]
            if isc(e) and W<=int(e)<W+64: e='&'+N.get(int(e)-W,'w%d'%(int(e)-W))
        elif op=='add.wrap':
            e=f'({v[0]} + {v[1]})'
            mm=re.fullmatch(r'\(1073741823 \+ \(z\((.*) < 1073741824\) \* \(\1 - 1073741823\)\)\)',e)
            if mm: e=f'@{mm.group(1)}'
            mm=re.fullmatch(r'\(268435455 \+ \(z\((.*) < 268435456\) \* \(\1 - 268435455\)\)\)',e)
            if mm: e=f'@{mm.group(1)}'
        elif op=='sub.wrap': e=f'({v[0]} - {v[1]})'
        elif op=='mul.wrap':
            e=f'({v[0]} * {v[1]})'
            if v[1]=='8' and v[0].startswith('@'): e=f'[{v[0][1:]}]'
        elif op=='bit.or':
            e=v[0] if v[0]==v[1] else f'({v[0]} | {v[1]})'
        elif op=='bit.and': e=f'({v[0]} & {v[1]})'
        elif op=='bit.xor': e=f'({v[0]} ^ {v[1]})'
        elif op=='udiv': e=f'({v[0]} / {v[1]})'
        elif op=='urem': e=f'({v[0]} % {v[1]})'
        elif op=='int.compare':
            k={1:'==',2:'!=',3:'<',4:'<=',5:'>',6:'>='}.get(int(attr),'?%s'%attr)
            e=f'{v[0]} {k} {v[1]}'
            mm=re.fullmatch(r'z\((.*)\) != 0',e)
            if mm: e=mm.group(1)
            mm=re.fullmatch(r'z\((.*)\) == 0',e)
            if mm: e=f'!({mm.group(1)})'
        elif op=='int.zero.extend': e=f'z({v[0]})'
        elif op=='int.truncate': e=f't({v[0]})'
        elif op=='checked.load.bits.le':
            o=v[1]
            mm=re.fullmatch(r'\[&(.*)\]',o)
            s=f'{v[0]}{o}' 
            if mm: s=mm.group(1)
            out.append(f'  {name} = {s}'); continue
        elif op=='checked.store.bits.le':
            o=v[1]; mm=re.fullmatch(r'\[&(.*)\]',o)
            s=f'{v[0]}{o}'
            if mm: s=mm.group(1)
            out.append(f'  {s} := {v[2]}'); expr[name]='m'; continue
        elif op in('call.direct','call.group_member'):
            args=[x for x in v if not re.fullmatch(r'P\d+|m|N\d+\.R[1-9]',x)]
            out.append(f'  {name} = {ent}({", ".join(args)})'); continue
        else: e=None
        if e is None:
            out.append(f'  {name} = {op} {ent or ""} {" ".join(v)} [{attr}]'); continue
        if len(e)>110 and uses.get(name,0)>1:
            out.append(f'  {name} = {e}')
        else: expr[name]=e
    print('\n'.join(out))
main(sys.argv[1])

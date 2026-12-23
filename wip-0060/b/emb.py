import re
def split(v):
    L=open(v).read().rstrip('\n').split('\n')
    return L[2:]
def renum(L):
    m={};n=0
    for l in L:
        k=re.match(r'(N\w+) ',l)
        if k: m[k[1]]=f'N{n}';n+=1
    return [re.sub(r'\bN\w+\b(?!=)',lambda x:m.get(x[0],x[0]),l) for l in L]
fold=split('nf.v')
assert fold[4]=='N2 constant 2147246079 -> T5',fold[4]
fold[4]='N2 constant 268500991 -> T5'
OLD='366744ab786d3a9eec14040886e5bc8b89b71fa3d176352c399d5e20002dd28a'
NEW='5a80377911ef7587df3e574ddab35e3210b0301684c8dc0dcefa9be0cc49b664'
i=[k for k,l in enumerate(fold) if OLD in l];assert len(i)==1
fold[i[0]]=fold[i[0]].replace(OLD,NEW)
s='\n'.join(split('v/F631.v'))
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
r('N86 int.compare P331 N85 -> T6 [1]','Na1 constant 255 -> T5\nNa2 bit.and P331 Na1 -> T5\nN86 int.compare Na2 N85 -> T6 [1]')
r('N101 checked.store.bits.le P447 P462 N100 P449 -> T2 [1,1]\nN102 constant 1 -> T5\nN103 add.wrap P462 N102 -> T5\n',
  'N102 constant 1 -> T5\nN103 add.wrap P462 N102 -> T5\nN101 checked.store.bits.le P447 N103 N100 P449 -> T2 [1,1]\n')
r('''N104 constant 0 -> T5
N105 add.wrap P484 N104 -> T5
N106 constant 0 -> T7
N107 checked.store.bits.le P466 N105 N106 P468 -> T2 [1,1]
''','''N104 constant 1 -> T5
N105 add.wrap P484 N104 -> T5
N106 constant 0 -> T7
Nb0 checked.store.bits.le P466 N105 N106 P468 -> T2 [1,1]
Nb1 constant 256 -> T5
Nb2 bit.and P479 Nb1 -> T5
Nb3 constant 0 -> T5
Nb4 int.compare Nb2 Nb3 -> T6 [2]
Nb5 int.zero.extend Nb4 -> T7
N107 checked.store.bits.le P466 Nb3 Nb5 Nb0 -> T2 [1,1]
''')
r('''N109 constant 1 -> T5
N110 add.wrap P484 N109 -> T5
N111 constant 268500991 -> T5
N112 call.direct entity=F393 N108 P467 N107 P472 P473 P474 P475 P476 P477 N110 N111 ->''',
'''N109 constant 2 -> T5
N110 add.wrap P484 N109 -> T5
Nc1 int.zero.extend N110 -> T4
Nc2 constant 1153202975288590336 -> T4
Nc3 bit.or Nc1 Nc2 -> T4
N112 call.direct entity=@fold32 N108 P467 N107 P472 P473 P474 P475 P476 P477 Nc3 ->''')
assert 268500991<<32==1153202975288590336,268500991<<32
cb=renum(s.split('\n'))
req=dict(l.split() for l in open('req.list') if re.match(r'F\d+ ',l))
cb=[re.sub(r'entity=(F\d+)',lambda m:'entity='+req[m[1]],l) for l in cb]
R='R '+open('v/F631.v').readline().split()[1]
rd=lambda p:open(p).read().rstrip('\n').split('\n')
b=[R,'F300']+rd('std32.def')+rd('io32.def')+['define @fold32']+fold+['end','define @cbfx32']+cb+['end','replace F300 @std32','replace F508 @io32','replace F631 @cbfx32']
open('s3.batch','w').write('\n'.join(b)+'\n')

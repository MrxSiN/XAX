import sys,random,os,struct
W=sys.argv[1]; R=sys.argv[2]; sys.path[:0]=[W+'/benchmarks',W+'/reference',W+'/src',W+'/tests']
from jsonmin import reference_jsonmin
rng=random.Random(20261224)
def ws(): return ''.join(rng.choice(' \t\n\r') for _ in range(rng.randrange(3)))
def st():
    return '"'+''.join(rng.choice(['a','é','€','😀','\\n','\\"','\\\\','\\u00e9','\\ud83d\\ude00','/',' ','\x7f','\\/','\\ud800','z'*9]) for _ in range(rng.randrange(8)))+'"'
def num(): return rng.choice(['0','-0','1','-12','3.25','1e5','1E+7','2.5e-3','01','-','1.','.5','9'*30,'+1'][:14 if rng.random()<.08 else 8])
def val(d):
    k=rng.randrange(7 if d<6 else 4)
    if k==0: return st()
    if k==1: return num()
    if k==2: return rng.choice(['true','false','null'])
    if k==3: return num()
    if k in(4,6): return '['+ws()+(ws()+','+ws()).join(val(d+1) for _ in range(rng.randrange(5)))+ws()+']'
    return '{'+ws()+(ws()+','+ws()).join(st()+ws()+':'+ws()+val(d+1) for _ in range(rng.randrange(4)))+ws()+'}'
os.makedirs(R+'/in',exist_ok=True); n=0; exp=[]
docs=[]
for i in range(1500):
    b=bytearray((ws()+val(0)+ws()).encode())
    if i%3==0 and b:
        for _ in range(rng.randrange(1,3)):
            j=rng.randrange(len(b)); c=rng.randrange(3)
            if c==0: b[j]=rng.randrange(256)
            elif c==1: del b[j]
            else: b.insert(j,rng.randrange(256))
            if not b: b=bytearray(b' ')
    docs.append(bytes(b))
docs+= [b'',b' ',b'['*512+b']'*512,b'['*513+b']'*513,b'['*200+b']'*200,('['+','.join('"k%d"'%i for i in range(200000))+']').encode()]
r0=reference_jsonmin(b'[1]'); print('ref shape',r0)
for i,b in enumerate(docs):
    open(f'{R}/in/{i}','wb').write(b); r=reference_jsonmin(b); exp.append(r)
import pickle; pickle.dump(exp,open(R+'/exp','wb')); print(len(docs))

import subprocess,sys,random,glob
from concurrent.futures import ThreadPoolExecutor as P
W='../w'
def b(inst,a,inp): return subprocess.run([W,'bbc.exe']+a,input=inp,capture_output=True,cwd=inst,timeout=300)
R=random.Random(5); src=[open(f,'rb').read() for f in glob.glob('/home/user/BBC/**/*.bf',recursive=True)]
for _ in range(25):
    s=''
    for _ in range(R.randint(3,25)): s+=R.choice(['+','-','++','>','<','>>','.',',','[-]','[->+<]','[->++>-<<]','[>]','[.-]','+'*130,'>'*130])
    src.append(s.encode())
src+=[b'',b'[',b']',b'+[']
jobs=[(['bind',t,O],s) for s in src for t in ('windows-x86_64','android-arm64','android-arm64-jni:Java_a_b','windows-x86_64-io','android-arm64-io','android-arm64-jio:Java_a_b') for O in('-O0','-O1')]
jobs+=[(['emit-bfx',O],s) for s in src for O in('-O0','-O1')]+[(['emit-bfx','-O0','--cells','int32'],s) for s in src]+[(['bind','windows-x86_64','-O0','--cells','int32'],s) for s in src[7:]]
def one(j):
    x,y=b('inst',*j),b('inst3',*j); return j[0],len(j[1]),x.returncode==y.returncode and x.stdout==y.stdout and x.stderr==y.stderr,x.returncode
with P(4) as ex: r=list(ex.map(one,jobs))
bad=[x for x in r if not x[2]]; print('jobs',len(r),'exit codes',{c:sum(x[3]==c for x in r) for c in {x[3] for x in r}},'different',len(bad)); print(bad[:5])

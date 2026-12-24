# corpus.py <compiler A> <compiler B> <outdir> <maxbytes> [jobs]: resolve+build every .xax of the repository with both; outputs, records and exit codes must match
import sys,os,subprocess,hashlib,concurrent.futures as cf
a,b,out,mx=sys.argv[1:5]; jobs=int(sys.argv[5]) if len(sys.argv)>5 else 3
R='/home/user/wt/wasm-workload/'; os.makedirs(out,exist_ok=True)
fs=[f for f in subprocess.run(['git','-C',R,'ls-files','*.xax'],capture_output=True,text=True).stdout.split('\n') if f and os.path.getsize(R+f)<int(mx)]
def h(p): return hashlib.sha1(open(p,'rb').read()).hexdigest()[:12] if os.path.exists(p) else None
def one(c,f,t):
    r=[]
    def run(*x):
        try: return subprocess.run([c,*x],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=120).returncode
        except subprocess.TimeoutExpired: return 'timeout'
    e=run('resolve',R+f,t+'.s'); r.append((e,h(t+'.s')))
    src=t+'.s' if e==0 else R+f
    r.append((run('build',src,t+'.o',t+'.p'),h(t+'.o'),h(t+'.p')))
    r.append((run('verify',R+f,t+'.v'),h(t+'.v')))
    for x in 'sopv':
        if os.path.exists(t+'.'+x): os.remove(t+'.'+x)
    return r
def job(i): 
    f=fs[i]; return f,one(a,f,f'{out}/{i}a'),one(b,f,f'{out}/{i}b')
bad=0; built=0; verified=0
with cf.ThreadPoolExecutor(jobs) as ex, open(out+'/log','w') as log:
    for f,x,y in ex.map(job,range(len(fs))):
        print(f,x,y if y!=x else 'same',file=log,flush=True)
        built+=x[1][0]==0; verified+=x[2][0]==0
        if x!=y: bad+=1; print('DIFF',f,x,y,flush=True)
print(len(fs),'stores; built',built,'verified',verified,'different',bad)

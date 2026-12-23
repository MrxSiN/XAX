import random,subprocess,sys,time
seed=int(sys.argv[1]); R=random.Random(seed); T=time.time()+45
def fold(p,f,pre): return subprocess.run(['./bfi',f],input=pre+p.encode()+b'\0',capture_output=True,timeout=20)
def gen(d=0):
    s=''
    for _ in range(R.randint(1,7)):
        r=R.random()
        if r<.35: s+=R.choice('+-')*R.choice([1,1,2,3,5,126,127,128,129,255] if R.random()<.12 else [1,1,2,3])
        elif r<.8: s+=R.choice('><')*R.choice([1,1,2,3,4,126,127,128,130] if R.random()<.06 else [1,1,2])
        elif r<.86: s+=R.choice('.,')
        elif r<.9: s+=R.choice(['[-]','[+]','[--]','[->+<]','[-<+>]','[]'])
        elif d<3: s+='['+gen(d+1)+']'
    return s
def match(c,o,cl):
    m={};st=[]
    for i,x in enumerate(c):
        if x[0]==o: st.append(i)
        elif x[0]==cl: j=st.pop(); m[i]=j; m[j]=i
    return m
def parse(b):
    o=[];i=0;s=lambda v:v-256 if v>127 else v
    while i<len(b):
        c=b[i]
        if c==0:o.append('0');i+=1
        elif c==1:o.append(('A',s(b[i+1]),s(b[i+2])));i+=3
        elif c in(3,4):o.append(('CM'[c-3],s(b[i+1])));i+=2
        else: assert chr(c) in '+-.,[]<>',b.hex(); o.append(chr(c));i+=1
    return o
def run(c,tape,p,inp,LO,HI,lim):
    tape=list(tape);out=[];ii=0;m=match(c,'[',']');E=len(tape);i=0;n=0
    while i<len(c):
        n+=1
        if n>lim: return None
        x=c[i]
        if x in('+','-'):
            v=tape[p]+(1 if x=='+' else -1)
            if not LO<=v<=HI: return 4,out
            tape[p]=v
        elif x in('>','<'):
            p+=1 if x=='>' else -1
            if not 0<=p<E: return 1,out
        elif x=='.':
            if not 0<=tape[p]<=255: return 5,out
            out.append(tape[p])
        elif x==',': tape[p]=inp[ii] if ii<len(inp) else 0; ii+=1
        elif x=='[':
            if tape[p]==0:i=m[i]
        elif x==']':
            if tape[p]!=0:i=m[i]
        elif x=='0':
            if tape[p]<0: return 4,out
            tape[p]=0
        elif x[0]=='A':
            a=p+x[1]
            if not 0<=a<E: return 1,out
            v=tape[a]+x[2]
            if not LO<=v<=HI: return 4,out
            tape[a]=v
        elif x[0]=='C':
            if not 0<=p+x[1]<E: return 1,out
        else:
            p+=x[1]
            if not 0<=p<E: return 1,out
        i+=1
    return 0,out,tape,p
n=k=0;st={}
while time.time()<T:
    p=gen(); a=fold(p,'/home/user/BBC/compiler/fold.bf',b''); b=fold(p,'fold.bf',b'\0'); assert a.stdout==b.stdout and not b.stderr,p
    r=fold(p,'fold.bf',b'\1'); assert not r.stderr,(p,r.stderr); c=parse(r.stdout); n+=1
    assert 2 not in r.stdout or any(1 for _ in c)
    for _ in range(12):
        E=R.choice([4,9,40,300]); HI=R.choice([3,60,300]); LO=-HI-1
        tp=[R.choice([0,0,HI,LO,HI-1,LO+1,R.randint(LO,HI)]) for _ in range(E)]; q=R.randrange(E); inp=[R.randint(0,min(HI,255)) for _ in range(R.randint(0,4))]
        x=run(p,tp,q,inp,LO,HI,60000)
        if x is None: continue
        y=run(c,tp,q,inp,LO,HI,60000); assert x==y,(p,r.stdout.hex(),tp,q,inp,x[:2],y[:2]); k+=1; st[x[0]]=st.get(x[0],0)+1
print('ok programs',n,'runs',k,'statuses',st)

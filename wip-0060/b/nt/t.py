import random,subprocess,sys,time,os
seed=int(sys.argv[1]); R=random.Random(seed); T=time.time()+float(sys.argv[2]); INST=os.path.abspath(sys.argv[3]); D=f'w{seed}'; os.makedirs(D,exist_ok=True); W=os.path.abspath('../w'); HERE=os.getcwd()
FAST=len(sys.argv)>4
def sh(c,**k): return subprocess.run(c,capture_output=True,timeout=120,**k)
def gen(d=0):
    s=''
    for _ in range(R.randint(1,7)):
        r=R.random()
        if r<.4: s+=R.choice('+-')*R.choice([1,1,2,3,126,127,128,129,255,256] if R.random()<.15 else [1,1,2,3])
        elif r<.75: s+=R.choice('>><')*R.choice([1,1,2,3,4,126,127,128,130] if R.random()<.06 else [1,1,2])
        elif r<.83: s+=R.choice('..,')
        elif r<.9: s+=R.choice(['[-]','[+]','[->+<]','[-<+>]','[]'])
        elif d<3: s+='['+gen(d+1)+']'
    return s
n=k=0; st={}
while time.time()<T:
    p=gen(); init=0; start=0; pre=''
    if R.random()<.4:
        r=R.choice([1,1,2,3,4,127,128]); pre='+'*16+'[->'+'+'*128+'<]>[->'+'+'*128+'<]>[->'+'+'*128+'<]>'
        start=4
        if R.random()<.5: pre+='>'+'-'*r+'<[->'+'+'*64+'<]>'; init=2**31-r
        else: r-=1; pre+='>'+'+'*r+'<[->'+'-'*64+'<]>'; init=-2**31+r
    q=pre+p; open(f'{D}/p.bf','w').write(p); arts=[]
    for tgt,ext in (('windows-x86_64','exe'),('windows-x86_64-io','dll'),('android-arm64-io','so')):
        for O in ('-O1',) if pre else ('-O0','-O1'):
            a=f'{HERE}/{D}/{tgt}{O}.{ext}'; c=sh([W,'bbc.exe','compile',tgt,O,a,'--cells','int32'],input=q.encode(),cwd=INST); assert c.returncode==0,(tgt,O,q,c); arts.append((tgt,O,a))
    n+=1
    for _ in range(3):
        inp=''.join('%02x'%R.randrange(256) for _ in range(R.randint(0,5))) or 'z'
        for tgt,O,a in arts:
            io='io' in tgt; b=R.choice([0,0,1,2,5]) if io and not pre and (O=='-O0' or not any(x in p for x in('[-]','[+]'))) else 0
            e=sh(['./ref',f'{D}/p.bf',str(init),str(start),inp.replace('z',''),str(b),'0' if io else '1']).stdout.decode().split(' '); s=int(e[0]); eo=e[1].strip()
            if s<0: continue
            if not io:
                x=sh([W,a],input=bytes.fromhex(inp.replace('z',''))); want={7:4,8:5}.get(s,s); assert x.returncode==want and (s or x.stdout.hex()==eo),(q,tgt,O,inp,want,eo,x)
            else:
                x=sh([W,'host.exe',a,inp,str(b)] if 'win' in tgt else ['qemu-aarch64','-L','/usr/aarch64-linux-gnu','./hosta',a,inp,str(b)]); got=x.stdout.decode().split()+['']; assert got[:2]==[str(s),eo],(p,init,tgt,O,inp,b,s,eo,x)
            k+=1; st[s]=st.get(s,0)+1
print('ok programs',n,'runs',k,'statuses',dict(sorted(st.items())))

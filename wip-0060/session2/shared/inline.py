# inline.py <pack.batch> <out>: expand @elf_st/@elf_ld calls in place, drop the helpers, renumber nodes
import re,sys
t=open(sys.argv[1]).read().split('\n'); out=t[:2]; i=2; total=0
def expand(site,kind,args,B64,MEMT):
    L=[]; k=[0]
    def n(x,res=B64):
        v=f"X{site}_{k[0]}"; k[0]+=1; L.append(f"{v} {x} -> {res}"); return v
    c=lambda v:n(f"constant {v}")
    p,addr=args[0],args[1]; mem=args[-1]
    eight=c(8); one=c(1); ff=c(255)
    s=n(f"checked.load.bits.le {p} {n(f'mul.wrap {c(29360188)} {eight}')} {mem}",f"{B64},{MEMT} [8,1]")
    r=n(f"checked.load.bits.le {p} {n(f'mul.wrap {n(f'add.wrap {s} {c(222)}')} {eight}')} {s}.R1",f"{B64},{MEMT} [8,1]")
    a=n(f"udiv {addr} {eight}"); d=n(f"sub.wrap {a} {r}")
    wa=n(f"mul.wrap {n(f'add.wrap {r} {n(f'udiv {d} {eight}')}')} {eight}")
    lane=n(f"bit.and {d} {c(7)}")
    f0=n(f"add.wrap {one} {n(f'mul.wrap {n(f'bit.and {lane} {one}')} {ff}')}")
    f1=n(f"add.wrap {one} {n(f'mul.wrap {n(f'bit.and {n(f'udiv {lane} {c(2)}')} {one}')} {c(65535)}')}")
    f2=n(f"add.wrap {one} {n(f'mul.wrap {n(f'udiv {lane} {c(4)}')} {c(4294967295)}')}")
    M=n(f"mul.wrap {n(f'mul.wrap {f0} {f1}')} {f2}")
    if kind=='st':
        o=n(f"checked.load.bits.le {p} {wa} {r}.R1",f"{B64},{MEMT} [8,1]")
        cut=n(f"mul.wrap {n(f'bit.and {n(f'udiv {o} {M}')} {ff}')} {M}")
        v=n(f"mul.wrap {n(f'bit.and {args[2]} {ff}')} {M}")
        nw=n(f"add.wrap {n(f'sub.wrap {o} {cut}')} {v}")
        L.append(f"{site} checked.store.bits.le {p} {wa} {nw} {o}.R1 -> {MEMT} [8,1]"); return L,None
    L.append(f"{site} checked.load.bits.le {p} {wa} {r}.R1 -> {B64},{MEMT} [8,1]")
    return L,n(f"bit.and {n(f'udiv {site} {M}')} {ff}")
while i<len(t):
    if not t[i].startswith('define '): out.append(t[i]); i+=1; continue
    j=t.index('end',i); body=t[i:j+1]; i=j+1
    if '@elf_' in body[0]: continue
    B64=next(l.split()[0] for l in body if re.match(r'T\d+ bits64$',l)); o2=[]; ren={}; ns=0
    for l in body:
        m=re.match(r'^(N\d+) call\.direct entity=@elf_(st|ld) (.*) -> (\S+)$',l)
        if m:
            L,b=expand(m[1],m[2],m[3].split(),B64,m[4].split(',')[-1]); o2+=L; ns+=1
            if b: ren[m[1]]=b
        else: o2.append(l)
    if ren:
        defs={k for k in ren}
        def f(l):
            head,sp,rest=l.partition(' ')
            if head in defs: 
                return l if 'checked.load' in l else l
            return re.sub(r'(?<![\w.])(N\d+)(?![\w.])',lambda m:ren.get(m[1],m[1]),l)
        # the lane extraction itself must read the raw word
        o2=[l if any(l.startswith(b+' ') or l.startswith(f"X{s}_") for s,b in ren.items() if l.startswith('X'+s+'_')) else f(l) for l in o2]
        # args inside an expansion may name another site's byte
        o2=[re.sub(r'(?<![\w.])(N\d+)(?![\w.])',lambda m:(ren.get(m[1],m[1]) if not l.startswith('X'+m[1]+'_') else m[1]),l) if l.startswith('X') else l for l in o2]
    num={}
    for l in o2:
        m=re.match(r'^((?:N|X)\w+) ',l)
        if m: num[m[1]]=f"N{len(num)}"
    out+=[re.sub(r'(?<![\w@])(N\d+|XN\d+_\d+)(?!\w)',lambda m:num[m[1]],l) for l in o2]
    print(body[0],'sites',ns,'loads',len(ren),'nodes',len(num)); total+=ns
open(sys.argv[2],'w').write('\n'.join(out)); print('total',total)

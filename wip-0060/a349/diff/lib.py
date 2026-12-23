# scratch: differential of operations 79..95 (64 bit) against xax.int.checked, both run by the changed native oracle
import subprocess, sys, random
exec(open('/tmp/claude-0/s/057629755247/scratchpad/a349/mk.py').read())
from xax_selfhost_stdlib import checked_package
W='/tmp/claude-0/s/057629755247/scratchpad/a349'
ORACLE=sys.argv[1]
p=checked_package()
print('exports', ' '.join(sorted(p.functions)))
T=x86_64_windows_pe_target()
def run(path,cid,a,b):
    r=subprocess.run([ORACLE,'run',path,cid,str(a),str(b)],capture_output=True,text=True)
    return r.returncode, r.stdout.strip()
m=2**64-1; S=2**63
vals=[0,1,2,3,m,m-1,S,S+1,S-1,S-2,2**32-1,2**32,2**32+1,2**31,m//3,m//2+2]
rng=random.Random(349); vals+= [rng.getrandbits(64) for _ in range(6)]+[rng.getrandbits(33) for _ in range(3)]
ops={'add_overflows_u64':(79,True),'add_overflows_s64':(80,True),'sub_overflows_u64':(81,True),'sub_overflows_s64':(82,True),
     'mul_overflows_u64':(83,True),'add_sat_u64':(85,False),'add_sat_s64':(86,False),'sub_sat_u64':(87,False),'sub_sat_s64':(88,False)}
B[64]=bits_type(64)
total=bad=0
for name in sorted(p.functions):
    if name not in ops: print('no operation counterpart compared:', name); continue
    op,pred=ops[name]
    f=p.functions[name]
    lp='%s/diff/lib_%s.xax'%(W,name); open(lp,'wb').write(store(f,p.objects,T))
    g=GraphBuilder(); bl=g.block(B[64],B[64]); r=bl.op1(op,(bl.params[0],bl.params[1]),B[64]); bl.ret(r)
    h=g.function((B[64],B[64]),(B[64],)); op_path='%s/diff/op%d_64b.xax'%(W,op); open(op_path,'wb').write(store(h,g.objects.values(),T))
    for a in vals:
        for b in vals:
            lc,lo=run(lp,f.cid.hex(),a,b); oc,oo=run(op_path,h.cid.hex(),a,b)
            total+=1
            if pred: ok = lc==0 and (lo=='1')==((oc,oo)==(1,'trap 03')) and (oc==0 or oo=='trap 03') and lo in('0','1')
            else: ok = (lc,lo)==(oc,oo) and lc==0
            if not ok:
                bad+=1
                if bad<8: print('MISMATCH',name,a,b,(lc,lo),(oc,oo))
    print(name,'op',op,'cases',total,'mismatches',bad,flush=True)

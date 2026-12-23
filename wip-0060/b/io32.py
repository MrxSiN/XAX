import re,sys
from vg import *
f=Fn('v/F508.v'); f.cids=dict(l.split()[:2] for l in open('req.list').read().split('\n')[1:] if l)
EM='F1131'; NN=8   # int32 nodes 16..23: 4, 3, last cell, 2^31, 2^31-1, 256, 2, 5
HDR=[5,6,6,6,5,3]; HDR6=[6,6,6,6,5,3,6]
P=lambda b,i:[0,b,i]; N=lambda b,n,r=0:[1,b,n,r]
seq=lambda b,lo,hi: sum((P(b,i) for i in range(lo,hi)),[])
LD=[2,6,3,2,4,1]; ST=[1,3,2,4,1]
def begin(name):
    ps=f.add(name,'B21'); g=Bld(f,name,EM); g.st=(ps[6],ps[7],ps[8],ps[15]); g.p=ps; g.rec=ps[2]; return g
def fin(g,target):
    a=list(g.p); a[2]=g.rec; a[6],a[7],a[8],a[15]=g.st
    f.blocks[g.name][2]=f'br {target}({",".join(a)})'
def test(name,cond,yes,no):
    ps=f.add(name,'B21'); g=Bld(f,name,EM); a=list(ps)
    if cond=='profile': x,m=g.load8(ps[0],5,ps[2]); a[2]=m; c=g.cmp(1,x,1)
    else: c=g.cmp(1,ps[28],cond)
    f.blocks[name][2]=f'cbr {c} {yes}({",".join(a)}) {no}({",".join(a)})'
def redirect(frm,old,new):
    t=f.blocks[frm][2]; assert t.count(old+'(')==1,(frm,t); f.blocks[frm][2]=t.replace(old+'(',new+'(')
def operand(g,k):
    x,g.rec=g.load8(g.p[0],g.op('add.wrap',g.p[17],8+k),g.rec); return g.absneg(x)
def cidx(g,a): return g.op('add.wrap',a,g.op('mul.wrap',g.z(g.cmp(6,a,2)),14+NN))
def nxt(g,ln):
    ad=g.op('add.wrap',411041792,g.op('mul.wrap',g.op('add.wrap',g.p[17],ln),4))
    n,m=g.load32(g.st[0],ad,g.st[2]); g.st=(g.st[0],g.st[1],m,g.st[3]); return n
def fault(b,x,mem): return [3,5]+P(b,0)+N(0,x)+P(b,2)+P(b,3)+mem      # block 3 returns 3 + x
OVF,OUT=16,23                                                        # status 7, status 8
def addr(g,b,d,neg):
    g.emit(HDR+[3]+[63,1]+N(0,cidx(g,d))+[1,6,1,30]+[g.op('add.wrap',1,neg),2]+P(b,0)+N(b,0)+[1,6]+[57,2]+N(b,1)+N(0,18)+[1,15,1,5]+[2]+N(b,2)+[4,5]+seq(b,0,5))
b1_=lambda g:g.op('add.wrap',g.p[16],1)
# ADD d k
g=begin('Hadd'); b=g.p[16]; d,dn=operand(g,0); k,kn=operand(g,1); t=nxt(g,3); c=b1_(g)
addr(g,b,d,dn); g.emit([c,6]+seq(b,0,5)+N(b,1)); ck=cidx(g,k)
g.emit(HDR6+[6]+[38,3]+P(0,0)+P(c,5)+P(c,4)+LD
 +[1,2]+N(c,0)+N(0,19)+[1,6]+[g.op('add.wrap',1,kn),2]+N(c,1)+N(0,ck)+[1,6]+[1,2]+N(c,2)+N(0,19)+[1,6]
 +[39,4]+P(0,0)+P(c,5)+N(c,3)+N(c,0,1)+ST+[57,2]+N(c,g.op('sub.wrap',2,kn))+N(0,ck)+[1,15,1,3]
 +[2]+N(c,5)+fault(c,OVF,N(c,4))+[t,5]+seq(c,0,4)+N(c,4)); fin(g,'B35')
# CHECK d, MOVE d
for name,move in (('Hchk',0),('Hmov',1)):
    g=begin(name); b=g.p[16]; d,dn=operand(g,0); t=nxt(g,2); addr(g,b,d,dn)
    g.emit([t,5]+(N(b,1)+seq(b,1,5) if move else seq(b,0,5))); fin(g,'B35')
# CLEAR: no rule lets it hide a decrement past -2^31
g=begin('Hclr'); b=g.p[16]
g.emit(HDR+[3]+[38,3]+P(0,0)+P(b,0)+P(b,4)+LD+[39,4]+P(0,0)+P(b,0)+N(0,0)+N(b,0,1)+ST+[57,2]+N(b,0)+N(0,20)+[1,15,1,5]
 +[2]+N(b,2)+fault(b,OVF,N(b,1))+[g.p[27],5]+seq(b,0,4)+N(b,1)); fin(g,'B35')
# + -
g=begin('Hinc'); b=g.p[16]; pl=g.z(g.cmp(1,g.p[28],43))
g.emit(HDR+[4]+[38,3]+P(0,0)+P(b,0)+P(b,4)+LD+[g.op('sub.wrap',2,pl),2]+N(b,0)+N(0,1)+[1,6]+[39,4]+P(0,0)+P(b,0)+N(b,1)+N(b,0,1)+ST
 +[57,2]+N(b,0)+N(0,g.op('add.wrap',19,pl))+[1,15,1,1]+[2]+N(b,3)+fault(b,OVF,N(b,2))+[g.p[27],5]+seq(b,0,4)+N(b,2)); fin(g,'B35')
# > <
g=begin('Hstep'); b=g.p[16]; r=g.z(g.cmp(1,g.p[28],62))
g.emit(HDR+[2]+[g.op('sub.wrap',2,r),2]+P(b,0)+N(0,16)+[1,6]+[57,2]+P(b,0)+N(0,g.op('mul.wrap',r,18))+[1,15,1,1]
 +[2]+N(b,1)+[4,5]+seq(b,0,5)+[g.p[27],5]+N(b,0)+seq(b,1,5)); fin(g,'B36')
# ,  : b calls, b+1 stores the value, b+2 returns 4 or 5
g=begin('Hread'); b=g.p[16]; c=b1_(g); e=g.op('add.wrap',b,2)
g.emit(HDR+[3]+[63,1]+N(0,1)+[1,6,1,24]+[5,18,3]+N(b,0)+P(0,4)+P(0,3)+[1,6]+[57,2]+N(b,1)+N(b,0)+[1,15,1,3]
 +[2]+N(b,2)+[c,6]+seq(b,0,5)+N(b,1)+[e,6]+seq(b,0,5)+N(b,1)
 +HDR6+[1]+[39,4]+P(0,0)+P(c,0)+P(c,5)+P(c,4)+ST+[1,g.p[27],5]+P(c,0)+N(0,0)+P(c,2)+P(c,3)+N(c,0)
 +HDR6+[6]+[2,2]+N(0,0)+N(0,1)+[1,6]+[57,2]+P(e,5)+N(e,0)+[1,15,1,1]+[72,1]+N(e,1)+[1,10]+[1,2]+N(0,9)+N(0,7)+[1,10]+[1,2]+N(e,3)+N(0,7)+[1,10]
 +[2,2]+N(e,4)+N(e,2)+[1,10]+[3,4]+N(e,5)+P(0,0)+P(e,3)+P(e,4)); fin(g,'B45')
# .  : b loads and checks 0..255 (as unsigned), b+1 calls the host
g=begin('Hwrite'); b=g.p[16]; c=b1_(g)
g.emit(HDR+[2]+[38,3]+P(0,0)+P(b,0)+P(b,4)+LD+[57,2]+N(b,0)+N(0,21)+[1,15,1,6]+[2]+N(b,1)+fault(b,OUT,N(b,0,1))+[c,6]+seq(b,0,4)+N(b,0,1)+N(b,0)
 +HDR6+[2]+[5,18,3]+P(c,5)+P(0,4)+P(0,3)+[1,6]+[57,2]+N(c,0)+N(0,0)+[1,15,1,2]+[2]+N(c,1)+[5,5]+seq(c,0,5)+[g.p[27],5]+seq(c,0,5)); fin(g,'B45')
for new,old,frm in (('Hadd','B161','B157'),('Hchk','B163','B159'),('Hmov','B164','B160'),('Hstep','B16','B171'),('Hread','B168','B14'),('Hwrite','B170','B169'),('Hinc0','B21','B152')):
    if new=='Hread': continue
    test('T'+new,'profile',new,old); redirect(frm,old,'T'+new)
test('Hinc0',0,'Hclr','Hinc')
ps=[p[0] for p in f.blocks['B168'][0]]; test('THread','profile','Hread','B168'); redirect('B14','B168','THread')
# edits of shared blocks: change constants the profile decides.  prof(b) puts the profile load at the front of a block
def prof(blk):
    ps=[p[0] for p in f.blocks[blk][0]]; f.blocks['X'+blk]=[[],[],None]; g=Bld(f,'X'+blk,EM); x,m=g.load8(ps[0],5,ps[2]); g.pr=g.z(g.cmp(1,x,1)); g.blk=blk; g.m=(ps[2],m); return g
def put(g):
    body=f.blocks.pop('X'+g.blk)[1]; b=f.blocks[g.blk]; o,m=g.m
    ns=[re.sub(rf'\b{o}\b',m,l) for l in b[1]]; b[1]=body+ns; b[2]=re.sub(rf'\b{o}\b',m,b[2])
def emits(blk):  # (line index, value)
    c={l.split()[0]:int(l.split()[2]) for l in f.blocks[blk][1] if re.match(r'N\d+ constant ',l)}
    return [(i,l.split()[7],c.get(l.split()[7])) for i,l in enumerate(f.blocks[blk][1]) if 'entity='+EM in l]
def setv(blk,k,new):
    i,v,_=emits(blk)[k]; w=f.blocks[blk][1][i].split(); assert w[7]==v; w[7]=new; f.blocks[blk][1][i]=' '.join(w)
def vals(blk): return [c for _,_,c in emits(blk)]
def find(blk,pat):
    v=vals(blk); h=[i for i in range(len(v)) if v[i:i+len(pat)]==pat]; assert len(h)==1,(blk,pat,h); return h[0]
# loop tests read a 32-bit cell
g=prof('B26'); k=find('B26',[2,12,3,2,1,1]); q=find('B26',[1,0,4,0]); six=g.op('mul.wrap',g.pr,6); a=g.op('sub.wrap',12,six); w=g.op('add.wrap',1,g.op('mul.wrap',g.pr,3)); z=g.op('sub.wrap',4,g.op('mul.wrap',g.pr,4))
setv('B26',k+1,a); setv('B26',k+4,w); setv('B26',q+2,z); put(g)
# block 3 returns 3 + 3x (byte) or 3 + x (int32); the budget check passes x = 1 or 3
g=prof('B167'); k=find('B167',[1,3,0,0,1,0,9,0]); setv('B167',k+6,g.op('sub.wrap',9,g.op('mul.wrap',g.pr,2))); put(g)
v=vals('B173'); h=[i for i in range(len(v)-6) if v[i:i+3]==[3,5,0] and v[i+5:i+9]==[1,0,1,0]]; print('B173',h,file=sys.stderr); assert h==[find('B173',[1,0,1,0,0])-5] if len(h)!=1 else 1
i,=h if len(h)==1 else (None,)
g=prof('B173'); setv('B173',i+7,g.op('add.wrap',1,g.op('mul.wrap',g.pr,16))); put(g)
# node count, int32 nodes, constant pool after them
v=vals('B6'); k=[i for i in range(len(v)) if v[i] is None]; print('B6 none',k,v[:14],file=sys.stderr)
i=k[2]; g=prof('B6'); old=emits('B6')[i][1]; tail='nB6_cnt'; e8=g.op('mul.wrap',g.pr,NN)
put(g); ln=emits('B6')[i][0]; f.blocks['B6'][1].insert(ln,f'{tail} add.wrap {old} {e8} -> T9'); setv('B6',i,tail)
m=re.fullmatch(r'br B165\((.*)\)',f.blocks['B6'][2]); a=m[1].split(','); assert len(a)==30
ps=f.add('Tn','B21'); f.blocks['Tn'][0]=[[p,t] for p,t in f.blocks['Tn'][0]]
f.blocks['B6'][2]='br Tn('+','.join(a[:29])+')'
g=Bld(f,'Tn',EM); x,m=g.load8(ps[0],5,ps[2]); two=g.c(2); aa=list(ps); aa[2]=m
f.blocks['Tn'][2]=f'cbr {g.cmp(1,x,1)} Hn({",".join(aa)}) B165({",".join(aa+[two])})'
g=begin('Hn')
g.emit([63,1]+N(0,1)+[1,6,1,30]+[2,2]+N(0,16)+N(0,1)+[1,6]+[2,2]+N(0,2)+N(0,17)+[1,6]+[63,1]+N(0,1)+[1,6,1,1]+[2,2]+N(0,19)+N(0,1)+[1,6]+[63,1]+N(0,1)+[1,6,1,24]+[1,2]+N(0,1)+N(0,1)+[1,6]+[1,2]+N(0,16)+N(0,1)+[1,6])
a=list(g.p); a[6],a[7],a[8],a[15]=g.st; f.blocks['Hn'][2]=f'br B165({",".join(a)},{g.c(2)})'
ns=f.blocks['B166'][1]; g=prof('B166'); e=g.op('mul.wrap',g.pr,NN); q13=g.op('add.wrap',13,e); q14=g.op('add.wrap',14,e)
names={v:[l.split()[0] for l in ns if re.match(rf'N\d+ constant {v} ',l)] for v in (13,14)}; assert all(len(x)==1 for x in names.values())
f.blocks['B166'][1]=[re.sub(rf'\b{names[13][0]}\b',q13,re.sub(rf'\b{names[14][0]}\b',q14,l)) for l in ns if l.split()[0] not in(names[13][0],names[14][0])]; put(g)
# profile 01 is no longer declined
B=f.blocks['B0']; B[1]=B[1][:7]; assert B[1][-1].startswith('N6 '); B[2]=B[2].replace('cbr N18 ','cbr N6 ').replace('N1,N17)','N1,N2)').replace('N8.R1','N2.R3'); assert not re.search(r'N(8|1[0-9])\b',B[2])
if __name__=='__main__': open('io32.def','w').write(f.text('io32'))

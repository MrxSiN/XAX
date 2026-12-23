import re,sys
from vg import *
f=Fn('v/F300.v'); f.cids=dict(l.split()[:2] for l in open('req.list').read().split('\n')[1:] if l)
EM='F1131'
HDR=[9,6,6,6,5,3,5,3,5,3]; HDR10=[10,6,6,6,5,3,5,3,5,3,6]
P=lambda b,i:[0,b,i]; N=lambda b,n,r=0:[1,b,n,r]
def seq(b,lo,hi): return sum((P(b,i) for i in range(lo,hi)),[])
def begin(name):
    ps=f.add(name,'B21'); g=Bld(f,name,EM); g.st=(ps[6],ps[7],ps[8],ps[15]); g.p=ps; g.rec=ps[2]; return g
def fin(g,target,over={}):
    a=list(g.p); a[2]=g.rec; a[6],a[7],a[8],a[15]=g.st
    for i,v in over.items(): a[i]=v
    f.blocks[g.name][2]=f'br {target}({",".join(a)})'
def test(name,cond,yes,no):   # block that tests profile or opcode
    ps=f.add(name,'B21'); g=Bld(f,name,EM)
    a=list(ps)
    if cond=='profile':
        x,m=g.load8(ps[0],5,ps[2]); a[2]=m; c=g.cmp(1,x,1)
    else: c=g.cmp(1,ps[28],cond)
    f.blocks[name][2]=f'cbr {c} {yes}({",".join(a)}) {no}({",".join(a)})'
def operand(g,k):
    x,g.rec=g.load8(g.p[0],g.op('add.wrap',g.p[17],8+k),g.rec); return g.absneg(x)
def cidx(g,a): return g.op('add.wrap',a,g.op('mul.wrap',g.z(g.cmp(6,a,2)),21)) # pool constant's node (7 int32 nodes come first)
def nxt(g,ln):  # block number of the instruction ln bytes on
    ad=g.op('add.wrap',411041792,g.op('mul.wrap',g.op('add.wrap',g.p[17],ln),4))
    n,m=g.load32(g.st[0],ad,g.st[2]); g.st=(g.st[0],g.st[1],m,g.st[3]); return n
def addr(g,b,d,neg):  # n0 4|d|  n1 p +- 4|d|  n2 n1 > last cell
    g.emit(HDR+[3]+[63,1]+N(0,cidx(g,d))+[1,6,1,30]+[g.op('add.wrap',1,neg),2]+P(b,0)+N(b,0)+[1,6]+[57,2]+N(b,1)+N(0,18)+[1,15,1,5]+[2]+N(b,2)+[4,9]+seq(b,0,9))
# ADD
g=begin('Hadd'); b=g.p[16]; d,dn=operand(g,0); k,kn=operand(g,1); t=nxt(g,3); b1=g.op('add.wrap',b,1)
addr(g,b,d,dn); g.emit([b1,10]+seq(b,0,9)+N(b,1)); ck=cidx(g,k)
g.emit(HDR10+[6]+[38,3]+P(0,6)+P(b1,9)+P(b1,8)+[2,6,3,2,4,1]
 +[1,2]+N(b1,0)+N(0,19)+[1,6] +[g.op('add.wrap',1,kn),2]+N(b1,1)+N(0,ck)+[1,6] +[1,2]+N(b1,2)+N(0,19)+[1,6]
 +[39,4]+P(0,6)+P(b1,9)+N(b1,3)+N(b1,0,1)+[1,3,2,4,1]
 +[57,2]+N(b1,g.op('sub.wrap',2,kn))+N(0,ck)+[1,15,1,3]
 +[2]+N(b1,5)+[3,9]+P(b1,0)+P(b1,1)+N(0,1)+seq(b1,3,8)+N(b1,4)+[t,9]+seq(b1,0,8)+N(b1,4)); fin(g,'B35')
# CHECK, MOVE
for name,move in (('Hchk',0),('Hmov',1)):
    g=begin(name); b=g.p[16]; d,dn=operand(g,0); t=nxt(g,2); addr(g,b,d,dn)
    g.emit([t,9]+(N(b,1)+seq(b,1,9) if move else seq(b,0,9))); fin(g,'B35')
# CLEAR
g=begin('Hclr'); b=g.p[16]
g.emit(HDR+[3]+[38,3]+P(0,6)+P(b,0)+P(b,8)+[2,6,3,2,4,1]+[39,4]+P(0,6)+P(b,0)+N(0,0)+N(b,0,1)+[1,3,2,4,1]+[57,2]+N(b,0)+N(0,20)+[1,15,1,5]
 +[2]+N(b,2)+[3,9]+P(b,0)+P(b,1)+N(0,1)+seq(b,3,8)+N(b,1)+[g.p[27],9]+seq(b,0,8)+N(b,1)); fin(g,'B35')
# dispatch
for new,old,frm in (('Hadd','B161','B157'),('Hchk','B163','B159'),('Hmov','B164','B160')):
    test('T'+new,'profile',new,old); t=f.blocks[frm][2]; assert t.count(old+'(')==1; f.blocks[frm][2]=t.replace(old+'(','T'+new+'(')
test('THclr',0,'Hclr','B173'); t=f.blocks['B172'][2]; assert t.count('B173(')==1; f.blocks['B172'][2]=t.replace('B173(','THclr(')
# block 0 of the decision: the seven int32 nodes first, then the constant pool
def args(t): return re.findall(r'(B\d+)\(([^)]*)\)',t)
(_,a),=args(f.blocks['B6'][2]); a=a.split(','); assert len(a)==30; print('B6 passes',a[28:],file=sys.stderr)
a28,a29=a[28],a[29]
# B6 -> B170 (29 args); B170 profile? B171 : B165(..,2) ; B171 -> B165(..,2) ; B165 done -> B167
f.blocks['B6'][2]='br B170('+','.join(a[:29])+')'
def two(blk):
    n=f'n2_{blk}'; f.blocks[blk][1].append(f'{n} constant 2 -> T9'); return n
t=f.blocks['B170'][2]; (y,ya),(no,na)=args(t); assert (y,no)==('B171','B167'); f.blocks['B170'][2]=t.replace(f'{no}({na})',f'B165({na},{two("B170")})')
(y,ya),=args(f.blocks['B171'][2]); assert y=='B167'; f.blocks['B171'][2]=f'br B165({ya},{two("B171")})'
t=f.blocks['B165'][2]; assert args(t)[1][0]=='B170'; f.blocks['B165'][2]=t.replace('B170(','B167(')
# pool nodes: k is node k+14 (byte) or k+21 (int32); the first adds to node 1.  B166: prev = p29+13-(p29==2)*14
ns=f.blocks['B166'][1]; ps=[p[0] for p in f.blocks['B166'][0]]
print('\n'.join(ns[:14]),file=sys.stderr)
i13=[i for i,l in enumerate(ns) if re.match(r'N\d+ constant 13 ',l)]; i14=[i for i,l in enumerate(ns) if re.match(r'N\d+ constant 14 ',l)]; assert len(i13)==len(i14)==1
f.blocks['Btmp']=[[],[],None]; g=Bld(f,'Btmp',EM); x,m=g.load8(ps[0],5,ps[2]); e=g.op('mul.wrap',g.z(g.cmp(1,x,1)),7)
q13=g.op('add.wrap',13,e); q14=g.op('add.wrap',14,e); new=f.blocks.pop('Btmp')[1]
n13=ns[i13[0]].split()[0]; n14=ns[i14[0]].split()[0]
ns=[l for i,l in enumerate(ns) if i not in(i13[0],i14[0])]
ns=[re.sub(rf'\b{n13}\b',q13,re.sub(rf'\b{n14}\b',q14,l)) for l in ns]; f.blocks['B166'][1]=new+ns
t=f.blocks['B166'][2]; (_,a),=args(t); a=a.split(','); assert a[2]==ps[2]; a[2]=m; f.blocks['B166'][2]='br B165('+','.join(a)+')'
# folded int32 records are lowered now: no pre-pass flag, no decline
for b in ('B168','B169'): del f.blocks[b]; f.order.remove(b)
t=f.blocks['B4'][2]; assert t.count('B168(')==1; f.blocks['B4'][2]=t.replace('B168(','B6(')
def cut(blk,first,last,old,new):
    ns=f.blocks[blk][1]; n=[l.split()[0] for l in ns]; i,j=n.index(first),n.index(last); del ns[i:j+1]
    t=f.blocks[blk][2]; assert len(re.findall(rf'\b{old}\b',t))==1; f.blocks[blk][2]=re.sub(rf'\b{old}\b',new,t)
cut('B3','N26','N28','N28','N25'); cut('B12','N427','N434','N434','N411')
if __name__=='__main__': open('std32.def','w').write(f.text('std32'))

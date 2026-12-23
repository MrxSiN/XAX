# scratch generator for the #352 bounded-stack batch (input construction only; not committed)
import sys
sys.path.insert(0,__import__('os').path.dirname(__file__))
from xv import Fn
D=['pd','vd','mem']; G=['pg','vg','mem']
DP=[('d','pd'),('dv','vd'),('dm','mem')]; GP=[('g','pg'),('gv','vg'),('gm','mem')]
IDENT=b'xax-bounded-stack-v1'
CARRIER=[len(IDENT)]+list(IDENT)   # the body words of the carrier: ULEB length, identity

def walk():
    f=Fn('bsc_walk',DP+[('s','u64'),('L','u64')],['u64']+D,
         [(n,'u64') for n in ('i','b','nb','nn','j','op','nv','edges')])
    def rd(at): return f.load('d',f.add('s',at))
    def bump(name,by): f.set(name,f.add(name,by))
    def take(name):  # name = stream[i]; i += 1
        f.set(name,rd('i')); bump('i',1)
    def skip_value():  # a value is [tag, a, b] or [tag, a, b, c]
        tag=rd('i'); bump('i',f.add(3,f.ne(tag,0)))
    def ret(code): f.ret(code,'d','dv','dm')
    f.set('i',2); f.set('b',0); f.set('nb',rd(0))
    for n in ('nn','j','op','nv','edges'): f.set(n,0)
    f.br('head')
    f.block('head'); f.cbr(f.cmp(f.band(f.lt('b','nb'),f.lt('i','L')),0,2),'blk','done')
    f.block('blk'); np=rd('i'); bump('i',f.add(1,np)); take('nn'); f.set('j',0); f.br('nodes')
    f.block('nodes'); f.cbr(f.cmp(f.band(f.lt('j','nn'),f.lt('i','L')),0,2),'node','term')
    f.block('node'); take('op'); f.cbr(f.cmp('op',43,1),'found_indirect','n2')
    f.block('found_indirect'); ret(2)
    f.block('n2'); f.cbr(f.cmp('op',41,1),'found_callback','n3')
    f.block('found_callback'); ret(3)
    f.block('n3')
    member=f.mul(f.eq('op',4),3)
    ent=f.bor(f.bor(f.eq('op',5),f.eq('op',6)),f.bor(f.eq('op',30),f.eq('op',42)))
    bump('i',f.add(member,ent)); take('nv'); f.br('ops')
    f.block('ops'); f.cbr(f.cmp(f.band(f.ne('nv',0),f.lt('i','L')),0,2),'opsbody','opsdone')
    f.block('opsbody'); skip_value(); f.set('nv',f.sub('nv',1)); f.br('ops')
    f.block('opsdone'); nr=rd('i'); bump('i',f.add(1,nr))
    op=f.v('op')
    def rng(lo,n): return f.lt(f.sub(op,lo),n)
    attr=f.bor(f.bor(f.bor(rng(7,5),rng(20,21)),f.bor(f.eq(op,48),rng(52,2))),
               f.bor(f.bor(rng(55,3),f.eq(op,61)),f.bor(rng(63,4),rng(73,6))))
    f.cbr(f.cmp(attr,0,2),'attrs','nodenext')
    f.block('attrs'); na=rd('i'); bump('i',f.add(1,na)); f.br('nodenext')
    f.block('nodenext'); bump('j',1); f.br('nodes')
    # terminator: 1 branch, 2 conditional branch, 3 return, 4 trap
    f.block('term'); take('op'); f.cbr(f.cmp('op',1,1),'tbr','t2')
    f.block('tbr'); f.set('edges',1); f.br('edge')
    f.block('t2'); f.cbr(f.cmp('op',2,1),'tcbr','t3')
    f.block('tcbr'); skip_value(); f.set('edges',2); f.br('edge')
    f.block('t3'); f.cbr(f.cmp('op',3,1),'tret','ttrap')
    f.block('tret'); take('nv'); f.set('edges',0); f.br('vals')
    f.block('ttrap'); bump('i',2); f.br('blocknext')
    f.block('edge'); f.cbr(f.cmp(f.band(f.ne('edges',0),f.lt('i','L')),0,2),'edgebody','blocknext')
    f.block('edgebody'); bump('i',1); take('nv'); f.set('edges',f.sub('edges',1)); f.br('vals')
    f.block('vals'); f.cbr(f.cmp(f.band(f.ne('nv',0),f.lt('i','L')),0,2),'valsbody','edge')
    f.block('valsbody'); skip_value(); f.set('nv',f.sub('nv',1)); f.br('vals')
    f.block('blocknext'); bump('b',1); f.br('head')
    f.block('done'); ret(0)
    return f

def scan():
    f=Fn('bsc_scan',DP+GP,['u64']+D+G,
         [(n,'u64') for n in ('n','k','group','found','rec')])
    def ret(x): f.ret(x,'d','dv','dm','g','gv','gm')
    f.set('n',f.load('d',0)); f.set('k',0); f.set('group',0); f.set('found',0); f.set('rec',0); f.br('p1')
    f.block('p1'); f.cbr(f.cmp('k','n',3),'p1body','p1done')
    f.block('p1body'); f.set('rec',f.load('g',f.add(64,'k'))); kind=f.load('d','rec')
    f.cbr(f.cmp(kind,8,1),'isgroup','p1t')
    f.block('isgroup'); f.set('group',f.add('group',f.mul(f.eq('group',0),'rec'))); f.br('p1next')
    f.block('p1t'); f.cbr(f.cmp(f.load('d','rec'),6,1),'target','p1next')
    f.block('target'); nrefs=f.load('d',f.add('rec',1)); ln=f.load('d',f.add('rec',6))
    f.cbr(f.cmp(f.band(f.eq(nrefs,0),f.eq(ln,len(CARRIER))),0,2),'compare','p1next')
    f.block('compare')
    diff=f.v(0)
    for at,want in enumerate(CARRIER):
        diff=f.bor(diff,f.bin('bit.xor',f.load('d',f.add('rec',7+at)),want))
    f.set('found',f.bor('found',f.eq(diff,0))); f.br('p1next')
    f.block('p1next'); f.set('k',f.add('k',1)); f.br('p1')
    f.block('p1done'); f.cbr(f.cmp('found',0,1),'clean','chk')
    f.block('chk'); f.cbr(f.cmp('group',0,2),'retgroup','p2init')
    f.block('retgroup'); ret(f.add(f.mul('group',4),1))
    f.block('p2init'); f.set('k',0); f.br('p2')
    f.block('p2'); f.cbr(f.cmp('k','n',3),'p2body','clean')
    f.block('p2body'); f.set('rec',f.load('g',f.add(64,'k'))); f.cbr(f.cmp(f.load('d','rec'),7,1),'graph','p2next')
    f.block('graph'); nrefs=f.load('d',f.add('rec',1))
    ln=f.load('d',f.add(f.add('rec',6),nrefs)); start=f.add(f.add('rec',7),nrefs)
    r=f.call('@bsc_walk',['d','dv','dm',start,ln],['u64']+D)
    f.set('dm',r[3]); f.set('dv',r[2]); f.set('d',r[1]); f.set('group',r[0])
    f.cbr(f.cmp('group',0,2),'retgraph','p2next')
    f.block('retgraph'); ret(f.add(f.mul('rec',4),'group'))
    f.block('p2next'); f.set('k',f.add('k',1)); f.br('p2')
    f.block('clean'); ret(0)
    return f

# the state word between the pass that reads the object table and the pass that decides the status
STATE=37224458
PASS=['u64']+D+G

def first(F460):
    f=Fn('bsc_first',DP+GP,PASS)
    r=f.call(F460,['d','dv','dm','g','gv','gm'],PASS)
    for name,x in zip(('d','dv','dm','g','gv','gm'),r[1:]): f.set(name,x)
    s=f.call('@bsc_scan',['d','dv','dm','g','gv','gm'],PASS)
    for name,x in zip(('d','dv','dm','g','gv','gm'),s[1:]): f.set(name,x)
    f.store('g',STATE,s[0])
    f.ret(r[0],'d','dv','dm','g','gv','gm')
    return f

def words(text):
    b=text.encode(); return [1,len(b)]+[int.from_bytes(b[i:i+8],'little') for i in range(0,len(b),8)]
RECORD=58720264
CASES={1:('STACK-BOUND-RECURSION','an acyclic call graph','a recursion group'),
       2:('STACK-BOUND-INDIRECT-CALL','direct calls only','call.indirect'),
       3:('STACK-BOUND-CALLBACK','no foreign entry into the program','function.address')}

def decide(F679):
    f=Fn('bsc_decide',DP+GP,PASS,[(n,'u64') for n in ('res','at','rec')])
    res=f.load('g',STATE); w454=f.load('g',37224454); w456=f.load('g',37224456)
    f.set('res',res); f.set('at',RECORD); f.set('rec',0)
    f.cbr(f.cmp(f.band(f.band(f.ne(res,0),f.eq(w454,0)),f.eq(w456,0)),0,2),'emit','go')
    def put(x):
        f.store('g','at',x); f.set('at',f.add('at',1))
    f.block('emit')
    for w in words('XAX.BOUNDS.STACK'): put(w)
    f.set('rec',f.udiv('res',4))
    nrefs=f.load('d',f.add('rec',1))
    put(4)
    base=f.add(f.add('rec',2),nrefs)
    cid=[f.load('d',f.add(base,k)) for k in range(4)]
    for w in cid: put(w)
    f.set('res',f.band('res',3))
    f.cbr(f.cmp('res',1,1),'r1','n1')
    def rule(c):
        for t in CASES[c]:
            for w in words(t): put(w)
        f.br('seal')
    f.block('n1'); f.cbr(f.cmp('res',2,1),'r2','r3')
    f.block('r1'); rule(1)
    f.block('r2'); rule(2)
    f.block('r3'); rule(3)
    f.block('seal')
    f.store('g',58720257,'at'); f.store('g',58720258,1)
    f.store('g',37224454,1); f.store('g',37224453,0); f.br('go')
    f.block('go')
    r=f.call(F679,['d','dv','dm','g','gv','gm'],PASS)
    f.ret(*r)
    return f

def batch(root,view,F460,F679):
    out=['R '+root,view]
    out.append(walk().emit()); out.append(scan().emit())
    out.append(first(F460).emit()); out.append(decide(F679).emit())
    out.append('replace %s @bsc_first'%F460)
    out.append('replace %s @bsc_decide'%F679)
    return '\n'.join(out)+'\n'

if __name__=='__main__':
    root,view,f460,f679,path=sys.argv[1:6]
    open(path,'w').write(batch(root,view,f460,f679))

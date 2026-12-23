import pickle,re,sys
d=pickle.load(open('driver.pkl','rb'))
# compact printer: fold the clamp/word-address idiom into ld/st[base+k]
def simplify(t):
    L=t.split('\n')
    out=[]; defs={}
    for l in L:
        m=re.match(r'(N\d+) (\w+) (.*)$',l)
        if m: defs[m.group(1)]=(m.group(2),m.group(3).split())
    def const(x):
        d_=defs.get(x)
        return int(d_[1][0]) if d_ and d_[0]=='constant' else None
    def addr(x):
        # x = bit_or y y ; y = mul z 8 ; z = clamp(w)
        d_=defs.get(x)
        if not d_ or d_[0]!='bit_or' or d_[1][0]!=d_[1][1]: return None
        m=defs.get(d_[1][0])
        if not m or m[0]!='mul_wrap' or const(m[1][1])!=8: return None
        z=m[1][0]; a=defs.get(z)
        if a and a[0]=='add_wrap':
            mm=defs.get(a[1][1])
            if mm and mm[0]=='mul_wrap':
                sub=defs.get(mm[1][1])
                if sub and sub[0]=='sub_wrap':
                    return sub[1][0],[z,a[1][0],a[1][1],mm[1][0],mm[1][1],x,d_[1][0]]
        return None
    hidden=set(); rep={}
    for k,(op,args) in defs.items():
        r=addr(k)
        if r:
            w,hs=r; rep[k]=w; hidden.update(hs)
            mm=defs.get(w)
    def show(x):
        if x in rep:
            w=rep[x]; c=const(w)
            if c is not None: return '[%d]'%c
            m=defs.get(w)
            if m and m[0]=='add_wrap' and const(m[1][1]) is not None: hidden.add(w); hidden.add(m[1][1]); return '[%s+%d]'%(show(m[1][0]),const(m[1][1]))
            return '[%s]'%show(w)
        c=const(x)
        if c is not None: return str(c)
        return x
    body=[]
    for l in L:
        m=re.match(r'(N\d+) (\w+) (.*)$',l)
        if not m:
            body.append((None,re.sub(r'N\d+\b',lambda q:show(q.group(0)),l))); continue
        n,op,args=m.groups()
        toks=args.split()
        body.append((n,'%s = %s %s'%(n,op,' '.join(show(a) if re.match(r'N\d+$',a) else a for a in toks))))
    # drop hidden and constant lines
    for n,l in body:
        if n is None: out.append(l); continue
        if n in hidden or defs[n][0]=='constant': continue
        out.append(l.replace('checked_load_bits_le','ld').replace('checked_store_bits_le','st').replace(' [8, 1]',''))
    return '\n'.join(out)
def passthrough(t):
    return t
for a in sys.argv[1:]:
    print(simplify(d[int(a)]))

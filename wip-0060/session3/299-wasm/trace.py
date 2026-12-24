import re,sys
def load(path):
    params={}; edges={}; nodes={}; cur=None; order=[]
    for l in open(path):
        l=l.rstrip('\n')
        m=re.match(r'(B\d+)\((.*)\)$',l)
        if m:
            cur=m[1]; params[cur]=[p.split(':')[0] for p in m[2].split(',') if p]; order.append(cur); continue
        if cur is None: continue
        m=re.match(r'(N\d+) (.*)',l)
        if m: nodes[m[1]]=(cur,m[2])
        if l.startswith(('br ','cbr ')):
            for t,args in re.findall(r'(B\d+)\(([^)]*)\)',l):
                edges.setdefault(t,[]).append(args.split(',') if args else [])
    where={p:(b,i) for b,ps in params.items() for i,p in enumerate(ps)}
    def origin(v,seen=None):
        seen=set() if seen is None else seen
        if v in seen: return set()
        seen.add(v)
        if v in where:
            b,i=where[v]
            if b=='B0': return {'arg%d'%i}
            out=set()
            for a in edges.get(b,[]): out|=origin(a[i],seen)
            return out
        return {v}
    return params,nodes,origin

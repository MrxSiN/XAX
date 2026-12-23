import pickle, sys
sys.path.insert(0,'.')
from ir import *
res, taint = pickle.load(open("taint_222.pkl","rb"))
fs = load_all()
x86 = "F266 F388 F491 F519 F881 F889 F922 F929".split()
def isp(f, v): return any(k[0]=="ptr" and k[1]==222 for k in taint.get((f,v),()))
bad = 0
for f in x86:
    p = fs[f]
    defs = {n["n"]: n for b in p["blocks"] for n in b["nodes"]}
    inc = {}
    for b in p["blocks"]:
        for t, args in edges(b["term"]):
            for i, a in enumerate(args): inc.setdefault(p["blocks"][t]["params"][i][0], []).append(a)
    seen = set()
    stack = [n["args"][1] for ff,name,kind,slot,n in res if ff == f]
    while stack:
        v = stack.pop()
        if v in seen or not isp(f, v): continue
        seen.add(v)
        if v.startswith("P"):
            if v not in inc: print(f, "tainted function parameter", v); bad += 1; continue
            for a in inc[v]:
                if not isp(f, a): print(f, "param", v, "also gets untainted", a); bad += 1
                stack.append(a)
        else:
            n = defs[v.split(".")[0]]
            if n["op"].startswith("call"): print(f, "from call", v, n["ent"]); bad+=1; continue
            if n["op"].startswith("checked.load"): continue
            stack.extend(n["args"])
    # accesses whose address also carries other pointer kinds
    for ff,name,kind,slot,n in res:
        if ff==f:
            ks = {k for k in taint[(f,n["args"][1])] if k[0] in ("ptr","gs","g60")}
            if ks != {("ptr",222)}: print(f, name, "mixed", ks); bad+=1
print("bad", bad)

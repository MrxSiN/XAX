import pickle, sys, collections
sys.path.insert(0,'.')
from ir import *
res, taint = pickle.load(open("taint_222.pkl","rb"))
fs = load_all()
x86 = "F266 F388 F491 F519 F881 F889 F922 F929".split()
desc = collections.Counter()
for f in x86:
    p = fs[f]
    defs = {}
    pdefs = collections.defaultdict(list)
    for b in p["blocks"]:
        for n in b["nodes"]: defs[n["n"]] = n
        for t, args in edges(b["term"]):
            tp = p["blocks"][t]["params"]
            for i, a in enumerate(args): pdefs[tp[i][0]].append(a)
    memo = {}
    def small(v, seen):
        if v in memo: return memo[v]
        if v in seen: return True
        seen.add(v)
        v0 = v.split(".")[0]
        if v.startswith("P"):
            r = bool(pdefs[v]) and all(small(a, seen) for a in pdefs[v])
        else:
            n = defs[v0]; op = n["op"]
            if op == "constant": r = n["const"] < 256
            elif op == "bit.and": r = any(a in defs and defs[a]["op"]=="constant" and defs[a]["const"] < 256 for a in n["args"])
            elif op.startswith("int.zero.extend"): r = True if defs.get(n["args"][0],{}).get("op","").startswith("int.compare") else small(n["args"][0], seen)
            elif op.startswith("int.truncate"): r = small(n["args"][0], seen)
            elif op.startswith("checked.load"): r = (v0, ) and any(k[0]=="ptr" and k[1]==222 for k in taint.get((f,n["args"][1]),()))
            elif op in ("bit.or",): r = all(small(a, seen) for a in n["args"])
            else: r = False
        memo[v] = r
        return r
    for ff, name, kind, slot, n in res:
        if ff != f: continue
        if kind == "store":
            v = n["args"][2]
            s = small(v, set())
            d = defs.get(v.split(".")[0])
            desc[(f, s, None if s else (d["op"] if d else "param"))] += 1
        else:
            desc[(f, "load", n["attrs"])] += 1
for k, v in sorted(desc.items(), key=str): print(k, v)

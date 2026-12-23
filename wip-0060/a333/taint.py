# taint.py <slot-offset...> : every checked/growable load/store whose address derives from the pointer held in g[g60+slot]
import sys, pickle, collections
from ir import *
fs = load_all()
G60 = 29360188
slots = [int(x) for x in sys.argv[1:]]
# kinds: ('c',v) constant; ('g60',), ('gs',k) address of state slot k; ('ptr',k) value loaded from slot k (or derived)
def join(a, b):
    return a | b
taint = collections.defaultdict(set)   # (f, value) -> set of kinds
ret_t = collections.defaultdict(lambda: collections.defaultdict(set))
entry_t = collections.defaultdict(lambda: collections.defaultdict(set))
consts = {}
for f, p in fs.items():
    for b in p["blocks"]:
        for n in b["nodes"]:
            if n["op"] == "constant": consts[(f, n["n"])] = n["const"]
changed = True
accesses = {}
while changed:
    changed = False
    def add(key, ks):
        global changed
        if ks - taint[key]:
            taint[key] |= ks; changed = True
    for f, p in fs.items():
        for bi, b in enumerate(p["blocks"]):
            if bi == 0:
                for i, (name, _) in enumerate(b["params"]):
                    add((f, name), entry_t[f][i])
            for n in b["nodes"]:
                a = n["args"]; op = n["op"]; name = n["n"]
                if op == "constant":
                    if n["const"] == G60: add((f, name), {("a60",)})
                    continue
                at = [taint[(f, x)] for x in a]
                if op.startswith("checked.load") or op.startswith("growable.load"):
                    addr = at[1]
                    for k in addr:
                        if k[0] == "a60": add((f, name), {("g60",)})
                        if k[0] == "gs": add((f, name), {("ptr", k[1])})
                        if k[0] == "ptr": accesses[(f, name)] = ("load", k[1], n)
                    continue
                if op.startswith("checked.store") or op.startswith("growable.store"):
                    for k in at[1]:
                        if k[0] == "ptr": accesses[(f, name)] = ("store", k[1], n)
                    continue
                if op.startswith("int.compare"): continue
                if op.startswith("call.direct") or op.startswith("call.recursion"):
                    g = n["ent"]
                    if g in fs:
                        for i, x in enumerate(a):
                            if at[i] - entry_t[g][i]:
                                entry_t[g][i] |= at[i]; changed = True
                        for ri in range(len(n["res"])):
                            v = name + (f".R{ri}" if ri else "")
                            add((f, v), ret_t[g][ri])
                    continue
                if op.startswith("call"): continue
                merged = set()
                for x in at: merged |= x
                out = set()
                for k in merged:
                    if k[0] == "a60": out.add(k)
                    elif k[0] == "g60":
                        # g60 + small constant -> address of state slot
                        if op == "add.wrap":
                            c = [consts.get((f, x)) for x in a]
                            off = [v for v in c if v is not None and v < 1000]
                            if off: out.add(("gs", off[0]))
                        else: out.add(k)
                    elif k[0] == "gs": out.add(k)
                    elif k[0] == "ptr": out.add(k)
                add((f, name), out)
            t = b["term"]
            if t.startswith("ret"):
                for ri, v in enumerate(t.split()[1:]):
                    if taint[(f, v)] - ret_t[f][ri]:
                        ret_t[f][ri] |= taint[(f, v)]; changed = True
            for target, args in edges(t):
                tp = p["blocks"][target]["params"]
                for i, x in enumerate(args):
                    add((f, tp[i][0]), taint[(f, x)])
res = [(f, name, kind, slot, n) for (f, name), (kind, slot, n) in accesses.items() if slot in slots]
pickle.dump((res, {k: v for k, v in taint.items() if v}), open("taint_" + "_".join(map(str, slots)) + ".pkl", "wb"))
c = collections.Counter((f, kind, slot, n["res"] and n["res"][0], n["attrs"]) for f, name, kind, slot, n in res)
perf = collections.defaultdict(collections.Counter)
for (f, kind, slot, ty, attrs), v in c.items():
    perf[f][(slot, kind, attrs)] += v
print(len(res), "accesses in", len(perf), "functions")
for f in sorted(perf, key=lambda x: int(x[1:])):
    print(f, dict(perf[f]))

# gen_pack.py <viewdir> <out.batch> <state-slot> : pack the byte-per-word buffer held in state slot <slot> eight bytes to a word
import sys, re, pickle
sys.path.insert(0, '/tmp/claude-0/s/057629755247/scratchpad/a333')
from ir import *
viewdir, out, taintfile = sys.argv[1], sys.argv[2], sys.argv[3]
SLOT = 222
G60 = 29360188
res, taint = pickle.load(open(taintfile, "rb"))
fs = load_all(viewdir)
def isp(f, v): return any(k[0] == "ptr" and k[1] == SLOT for k in taint.get((f, v), ()))
sites = {}
for f, name, kind, slot, n in res:
    if slot == SLOT: sites.setdefault(f, {})[name] = (kind, n)
calls = {f: {n["ent"] for b in p["blocks"] for n in b["nodes"] if n["op"].startswith("call.direct")} for f, p in fs.items()}
# the family: functions with sites, and every function that reaches one without going through the entry's caller
roots = {}
target = set(sites)
changed = True
while changed:
    changed = False
    for f, cs in calls.items():
        if f not in target and cs & target:
            target.add(f); changed = True
# the entry that allocates the buffer: the highest ancestor kept is the one whose callers include main
def callers(f): return {g for g, cs in calls.items() if f in cs}
allocs = [f for f, p in fs.items() if f in target and any(n["op"] == "constant" and n["const"] == 29360299 for b in p["blocks"] for n in b["nodes"]) and not (f in sites)]
assert len(allocs) == 1, allocs
entry = allocs[0]
family = set()
def down(f):
    if f in family or f not in target: return
    family.add(f)
    for c in calls[f]: down(c)
down(entry)
skipped = sorted(set(sites) - family); sites = {f: v for f, v in sites.items() if f in family}; print("outside the entry, left byte per word:", skipped)
for f in family - {entry}:
    assert callers(f) <= family, (f, callers(f) - family)
order = []
def topo(f):
    if f in order: return
    for c in sorted(calls[f] & family, key=lambda x: int(x[1:])): topo(c)
    order.append(f)
topo(entry)

def vtypes(p):
    t = {}
    for b in p["blocks"]:
        for name, ty in b["params"]: t[name] = ty
        for n in b["nodes"]:
            for k, ty in enumerate(n["res"]):
                t[n["n"] + (f".R{k}" if k else "")] = ty.strip()
    return t

sig = set()
for f, s in sites.items():
    p = fs[f]; t = vtypes(p)
    for name, (kind, n) in s.items():
        a = n["args"]
        ptr, mem = p["types"][t[a[0]]], p["types"][t[a[-1]]]
        assert p["types"][t[a[1]]] == "bits64"
        if kind == "store": assert p["types"][t[a[2]]] == "bits64"
        assert n["attrs"] == "8,1", n
        sig.add((ptr, mem))
assert len(sig) == 1, sig
PTR, MEM = sig.pop()

class Body:
    def __init__(s, lines): s.lines = lines; s.k = 0
    def n(s, text, res="T1"):
        name = f"N{s.k}"; s.k += 1
        s.lines.append(f"{name} {text} -> {res}"); return name
    def c(s, v): return s.n(f"constant {v}")

def locate(b):
    """from P0=ptr, P1=byte address of the old byte's word, mem: -> (word byte address, factor, old word, memory)"""
    mem = "P%d" % b.memi
    eight = b.c(8)
    a = b.n(f"udiv P1 {eight}")
    g = b.c(G60)
    ga = b.n(f"mul.wrap {g} {eight}")
    s = b.n(f"checked.load.bits.le P0 {ga} {mem}", "T1,T2 [8,1]")
    so = b.c(SLOT)
    sa = b.n(f"add.wrap {s} {so}")
    sb = b.n(f"mul.wrap {sa} {eight}")
    r = b.n(f"checked.load.bits.le P0 {sb} {s}.R1", "T1,T2 [8,1]")
    d = b.n(f"sub.wrap {a} {r}")
    q = b.n(f"udiv {d} {eight}")
    w = b.n(f"add.wrap {r} {q}")
    wa = b.n(f"mul.wrap {w} {eight}")
    lane = b.n(f"urem {d} {eight}")
    one = b.c(1); two = b.c(2); four = b.c(4)
    l0 = b.n(f"bit.and {lane} {one}")
    f0 = b.n(f"mul.wrap {l0} {b.c(255)}")
    f0 = b.n(f"add.wrap {one} {f0}")
    l1 = b.n(f"udiv {lane} {two}")
    l1 = b.n(f"bit.and {l1} {one}")
    f1 = b.n(f"mul.wrap {l1} {b.c(65535)}")
    f1 = b.n(f"add.wrap {one} {f1}")
    l2 = b.n(f"udiv {lane} {four}")
    f2 = b.n(f"mul.wrap {l2} {b.c(4294967295)}")
    f2 = b.n(f"add.wrap {one} {f2}")
    fac = b.n(f"mul.wrap {f0} {f1}")
    fac = b.n(f"mul.wrap {fac} {f2}")
    old = b.n(f"checked.load.bits.le P0 {wa} {r}.R1", "T1,T2 [8,1]")
    return wa, fac, old

def helper(kind):
    st = kind == "store"
    lines = []
    name = "@elf_st" if st else "@elf_ld"
    lines.append(f"define {name}")
    lines.append("(T0,T1,T1,T2)->(T2)" if st else "(T0,T1,T2)->(T1,T2)")
    lines.append("B0(P0:T0,P1:T1,P2:T1,P3:T2)" if st else "B0(P0:T0,P1:T1,P2:T2)")
    b = Body(lines); b.memi = 3 if st else 2
    wa, fac, old = locate(b)
    ff = b.c(255)
    q = b.n(f"udiv {old} {fac}")
    byte = b.n(f"bit.and {q} {ff}")
    if st:
        cut = b.n(f"mul.wrap {byte} {fac}")
        rest = b.n(f"sub.wrap {old} {cut}")
        v = b.n(f"bit.and P2 {ff}")
        put = b.n(f"mul.wrap {v} {fac}")
        new = b.n(f"add.wrap {rest} {put}")
        m = b.n(f"checked.store.bits.le P0 {wa} {new} {old}.R1", "T2 [8,1]")
        lines.append(f"ret {m}")
    else:
        lines.append(f"ret {byte} {old}.R1")
    lines += [f"T0 {PTR}", "T1 bits64", f"T2 {MEM}", "end"]
    return lines

def body_of(path):
    lines = open(path).read().splitlines()
    return lines[2:]

defs = []
defs += helper("store"); defs += helper("load")
newname = {f: f"@p{f[1:]}" for f in order}
for f in order:
    lines = body_of(f"{viewdir}/{f}.v")
    s = sites.get(f, {})
    outl = []
    for l in lines:
        m = re.match(r"^(N\d+) (checked\.(load|store)\.bits\.le) (.*) -> (T\d+,T\d+|T\d+) \[8,1\]$", l)
        if m and m.group(1) in s:
            helper_name = "@elf_st" if m.group(3) == "store" else "@elf_ld"
            l = f"{m.group(1)} call.direct entity={helper_name} {m.group(4)} -> {m.group(5)}"
        m = re.match(r"^(N\d+ call\.direct entity=)(F\d+)( .*)$", l)
        if m and m.group(2) in newname:
            l = m.group(1) + newname[m.group(2)] + m.group(3)
        outl.append(l)
    assert sum(1 for l in outl if "@elf_" in l) == len(s), (f, len(s))
    if f == entry:
        # the buffer's words: cursor advance (bytes) becomes (bytes + 7) / 8
        defsm = {}
        for l in outl:
            m = re.match(r"^(N\d+) (.*) -> (.*)$", l)
            if m: defsm[m.group(1)] = (m.group(2).split(), m.group(3))
        capstores = []
        for name, (toks, ty) in defsm.items():
            if toks[0] == "checked.store.bits.le":
                addr = toks[2]
                # address expression descends from constant 29360299
                stack, seen, hit = [addr], set(), False
                while stack:
                    v = stack.pop().split(".")[0]
                    if v in seen or v not in defsm: continue
                    seen.add(v)
                    t = defsm[v][0]
                    if t[0] == "constant":
                        hit = hit or int(t[1]) == 29360299
                        continue
                    if t[0].startswith(("checked", "call")): continue
                    stack += t[1:]
                if hit: capstores.append((name, toks[3]))
        assert len(capstores) == 1, capstores
        cap = capstores[0][1]
        adv = [(name, toks, ty) for name, (toks, ty) in defsm.items() if toks[0] == "add.wrap" and cap in toks[1:]]
        assert len(adv) == 1, adv
        aname, toks, ty = adv[0]
        print("entry", entry, "cap value", cap, "cursor advance", aname, toks)
        idx = next(i for i, l in enumerate(outl) if l.startswith(aname + " "))
        other = [t for t in toks[1:] if t != cap][0]
        ins = [f"Nx7 constant 7 -> {ty}", f"Nxa add.wrap {cap} Nx7 -> {ty}", f"Nx8 constant 8 -> {ty}", f"Nxq udiv Nxa Nx8 -> {ty}"]
        outl[idx] = f"{aname} add.wrap {other} Nxq -> {ty}"
        outl[idx:idx] = ins
        ren = {}
        for l in outl:
            m = re.match(r"^(N[0-9a-z]+) ", l)
            if m: ren[m.group(1)] = f"N{len(ren)}"
        outl = [re.sub(r"\bN(?:\d+|x[0-9a-z])\b", lambda m: ren[m.group(0)], l) for l in outl]
    defs += [f"define {newname[f]}"] + outl + ["end"]

root = open(f"{viewdir}/{entry}.v").readline().split()[1]
text = [f"R {root}", entry] + defs + [f"replace {entry} {newname[entry]}"]
open(out, "w").write("\n".join(text) + "\n")
print("order", order, "sites", {f: len(s) for f, s in sites.items()}, "bytes", len("\n".join(text)))

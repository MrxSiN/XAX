import re, glob
def parse(path):
    lines = open(path).read().splitlines()
    fid = lines[1].split()[0]
    types = {}
    for l in lines:
        m = re.match(r"^T(\d+) (.*)$", l)
        if m: types["T" + m.group(1)] = m.group(2)
    blocks = []
    cur = None
    for l in lines[3:]:
        if l.startswith("B"):
            m = re.match(r"^B(\d+)\((.*)\)$", l)
            cur = dict(params=[p.split(":") for p in m.group(2).split(",")] if m.group(2) else [], nodes=[], term=None)
            blocks.append(cur)
        elif l.startswith("N"):
            body, _, res = l.partition(" -> ")
            attrs = None
            if res.endswith("]"):
                res, _, attrs = res.rpartition(" [")
                attrs = attrs[:-1]
            elif body.endswith("]"):
                body, _, attrs = body.rpartition(" [")
                attrs = attrs[:-1]
            toks = body.split()
            name, op = toks[0], toks[1]
            ent = None; const = None; ops = []
            rest = toks[2:]
            if op == "constant":
                const = int(rest[0], 0); rest = rest[1:]
            elif rest and rest[0].startswith("entity="):
                ent = rest[0][7:]; rest = rest[1:]
            if rest and rest[0].startswith("member="): rest = rest[1:]
            cur["nodes"].append(dict(n=name, op=op, const=const, ent=ent, args=rest, res=res.split(",") if res else [], attrs=attrs))
        elif l.startswith(("br ", "cbr ", "ret", "trap")):
            cur["term"] = l
    return dict(f=fid, types=types, blocks=blocks, sig=lines[2])

def edges(term):
    out = []
    if term.startswith("br ") or term.startswith("cbr "):
        for m in re.finditer(r"B(\d+)\(([^)]*)\)", term):
            out.append((int(m.group(1)), m.group(2).split(",") if m.group(2) else []))
    return out

def load_all(d="views"):
    return {p["f"]: p for p in (parse(x) for x in glob.glob(d + "/F*.v"))}

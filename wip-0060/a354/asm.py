"""Scratch: number hand-written XAX batch text (names -> P<i>/N<i>, types -> T<i>). No logic is generated."""
import re, sys

TYPES = {
    "FS": "form3 c0bccc4581f6497319c020d4f090f292851eaca295e91a3814668574aa3ec567",
    "PR": "form3 ea03b918f20d0a81a33884ee817f029b0acdbece68ae2d7bd3eeb935ccf3485b",
    "M": "form3 2b2704e5644b2a600cc1c05f91f133f54c03637cddb3aaf658a635fff068bd0a",
    "u64": "bits64", "u32": "bits32", "u8": "bits8", "b1": "bits1",
    "P8": "form2 ed7f465bd391df681fba3366051d89f1cf6dbd0fa4983971d7bb14a55f889d29",
    "CP8": "form2 f615ad96e3f3b84a7bfab041dde4598988ff2ff45d2c382c57a507016ef60f6b",
    "P32": "form2 4212a370a8bc08bf6d7e194762a534cbd58252e151bb2a165dadf6ec810aadff",
    "RO32": "form2 d977dfc7cf2f2954e96688f3569a15362592a66161c2e9ad41833123c8f50db8",
    "RES": "form4 933b152d7a3ae1cbd182fd6ece7825ad5a2536c7395b404382763b99acb94833",
    "V4K": "form4 053c0cc5fa60fb109dee697d038bf5c3f87f7ea1e9b07652db840c2ea260e6fc",
    "V64K": "form4 3f5c8e3779860667ed838f1c7bb30d71b46ddd4f748ba76b5572e95efbed172c",
    "V256": "form4 4776812445978ecc4336796680f50d1e24bc77be09ec5fdaca1098edd630d6f7",
    "V2K": "form4 17dc9022206439b71b0bf2e4c26ac879274349d584a122437a6a588a87cbe273",
}


def types(text):
    return [t for t in re.split(r"[,\s]+", text.strip()) if t]


class Fn:
    def __init__(self, name, ins, outs, sigs):
        self.name, self.ins, self.outs, self.sigs = name, ins, outs, sigs
        self.lines, self.order, self.vals, self.p, self.n = [], [], {}, 0, 0

    def t(self, name):
        if name not in TYPES:
            raise SystemExit(f"{self.name}: unknown type {name}")
        if name not in self.order:
            self.order.append(name)
        return f"T{self.order.index(name)}"

    def val(self, a):
        if a.startswith("#"):
            v, _, ty = a[1:].partition(":")
            self.lines.append(f"N{self.n} constant {int(v, 0)} -> {self.t(ty or 'u64')}")
            self.n += 1
            return f"N{self.n - 1}"
        if a not in self.vals:
            raise SystemExit(f"{self.name}: unknown value {a}")
        return self.vals[a]


def assemble(source, blocks_of=None):
    sigs, out, fn = {}, [], None
    src = [line.split("//")[0].strip() for line in source.splitlines()]
    for line in src:  # signatures first, so calls may go forward
        m = re.match(r"def (@\w+) \((.*)\) -> \((.*)\)$", line)
        if m:
            sigs[m[1]] = (types(m[2]), types(m[3]))
        m = re.match(r"ext (\w+) (\w{64}) \((.*)\) -> \((.*)\)$", line)
        if m:
            sigs["@" + m[1]] = (types(m[3]), types(m[4]), m[2])
    labels = {}
    for line in src:
        if not line or line.startswith("ext "):
            continue
        m = re.match(r"def (@\w+) ", line)
        if m:
            fn = Fn(m[1], *sigs[m[1]][:2], sigs)
            head = "(" + ",".join(fn.t(x) for x in fn.ins) + ")->(" + ",".join(fn.t(x) for x in fn.outs) + ")"
            # block labels of this function
            start = src.index(line)
            labels = {}
            for other in src[start + 1:]:
                if other == "end":
                    break
                b = re.match(r"(\w+)\((.*)\):$", other)
                if b:
                    labels[b[1]] = len(labels)
            continue
        if line == "end":
            out.append(f"define {fn.name}")
            out.append("(" + ",".join(f"T{fn.order.index(x)}" for x in fn.ins) + ")->(" + ",".join(f"T{fn.order.index(x)}" for x in fn.outs) + ")")
            out.extend(fn.lines)
            out.extend(f"T{i} {TYPES[t]}" for i, t in enumerate(fn.order))
            out.append("end")
            fn = None
            continue
        b = re.match(r"(\w+)\((.*)\):$", line)
        if b:
            params = []
            for item in filter(None, (x.strip() for x in b[2].split(","))):
                name, ty = item.split(":")
                fn.vals[name] = f"P{fn.p}"
                params.append(f"P{fn.p}:{fn.t(ty)}")
                fn.p += 1
            fn.lines.append(f"B{labels[b[1]]}({','.join(params)})")
            continue
        if line.startswith("br ") or line.startswith("cbr ") or line.startswith("ret"):
            words = line.split(None, 1)
            op, rest = words[0], words[1] if len(words) > 1 else ""
            if op == "ret":
                fn.lines.append(" ".join(["ret", *(fn.val(a) for a in rest.split())]))
                continue
            targets = re.findall(r"(\w+)\(([^)]*)\)", rest)
            cond = fn.val(rest.split()[0]) if op == "cbr" else None
            parts = []
            for label, args in targets:
                vals = [fn.val(a) for a in args.replace(",", " ").split()]
                parts.append(f"B{labels[label]}({','.join(vals)})")
            fn.lines.append(" ".join(x for x in [op, cond, *parts] if x))
            continue
        # node: [results =] op args [-> types] [[attrs]]
        attrs = ""
        m = re.search(r"\s(\[[^\]]*\])$", line)
        if m:
            attrs, line = " " + m[1], line[: m.start()]
        results = []
        if " = " in line:
            left, line = line.split(" = ", 1)
            results = types(left)
        rtypes = None
        if " -> " in line:
            line, r = line.split(" -> ", 1)
            rtypes = types(r)
        words = line.split()
        op, args = words[0], words[1:]
        entity = ""
        if op == "call":
            callee = args.pop(0)
            sig = fn.sigs[callee]
            entity = " entity=" + (sig[2] if len(sig) > 2 else callee)
            op, rtypes = "call.direct", sig[1]
            if len(args) != len(sig[0]):
                raise SystemExit(f"{fn.name}: {callee} takes {len(sig[0])}, got {len(args)}: {args}")
        elif op.startswith("call.foreign"):
            entity = " entity=" + args.pop(0)
        values = [fn.val(a) for a in args]
        if rtypes is None:
            raise SystemExit(f"{fn.name}: no result types: {line}")
        text = f"N{fn.n} {op}{entity}" + "".join(" " + v for v in values) + " -> " + ",".join(fn.t(x) for x in rtypes) + attrs
        fn.lines.append(text)
        if results and len(results) != len(rtypes):
            raise SystemExit(f"{fn.name}: {op} gives {len(rtypes)} results, named {results}")
        for k, name in enumerate(results):
            fn.vals[name] = f"N{fn.n}.R{k}" if k else f"N{fn.n}"
        fn.n += 1
    return "\n".join(out) + "\n"

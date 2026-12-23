# Scratch cross-check of a closure record against the Python reference decoder (independent of the tool).
import sys, re
from blake3 import blake3
from xax_compiler import StoreReader, decode_foreign_function, Kind
from xax_build import decode_provenance, decode_package
snap, art, prov, rec = (open(p, "rb").read() for p in sys.argv[1:5])
r = StoreReader(snap); objs = {o.cid: o for o in r.objects()}
def esc(b): return "".join(chr(c) if 33 <= c <= 126 and c != 92 else "\\x%02x" % c for c in b)
lines = rec.decode("ascii").split("\n")
# provenance envelope: length, cid, kind, schema, refs, body
p = 0
while prov[p] & 128: p += 1
p += 1
q = p + 35; refs = [prov[q + 32*i: q + 32*i + 32] for i in range(4)]
q += 128; n = prov[q]; body = prov[q+1:q+1+n]
idx = body[1:5]; digest, comp, low = body[5:37], body[37:69], body[69:101]
exp = ["xax-closure-v1", f"artifact blake3 {blake3(art).hexdigest()} bytes {len(art)}"]
assert digest == blake3(art).digest()
for name, i in zip(("snapshot", "request", "target", "profile"), idx): exp.append(f"{name} {refs[i].hex()}")
assert refs[idx[0]] == r.root_cid
exp += [f"compiler {comp.hex()}", f"lowering {low.hex()}", "producer " + (body[102:].hex() or "-"), f"objects {len(objs)}"]
for cid in sorted(objs):
    o = objs[cid]; exp.append(f"object {cid.hex()} {int(o.kind)}")
    if o.kind == Kind.TARGET:
        try: f = decode_foreign_function(o)
        except Exception: f = None
        if f: exp.append(f"import {cid.hex()} {esc(f.abi)} {esc(f.library)} {esc(f.name)}")
    if o.kind == Kind.PACKAGE:
        def cur(b):
            n = s = i = 0
            while True:
                c = b[i]; n |= (c & 127) << s; s += 7; i += 1
                if c < 128: return b[i:i+n]
        exp.append(f"package {cid.hex()} {esc(cur(o.body))}")
exp += ["end", ""]
bad = [(i, a, b) for i, (a, b) in enumerate(zip(exp, lines)) if a != b]
print("lines", len(lines), len(exp), "imports", sum(l.startswith("import ") for l in lines), "diff", len(bad), bad[:3])
assert exp == lines
print("MATCH")

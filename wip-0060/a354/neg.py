# Scratch negative cases: stores rebuilt record by record (led.snap is the base).
import subprocess, os, sys
sys.path.append("/home/user/wt/closure-record/compiler/reference")
from blake3 import blake3
def uleb(n):
    out = bytearray()
    while True:
        b = n & 127; n >>= 7
        out.append(b | (128 if n else 0))
        if not n: return bytes(out)
def read(b, p):
    n = s = 0
    while True:
        c = b[p]; n |= (c & 127) << s; s += 7; p += 1
        if c < 128: return n, p
data = open("led.snap", "rb").read(); prov = open("led.prov", "rb").read()
root = data[7:39]; count, p = read(data, 39); non, p = read(data, p); flags, p = read(data, p)
recs = []
for _ in range(count):
    n, q = read(data, p); recs.append(data[q:q + n]); p = q + n
tail = data[p:]
def store(rs, root=root): return data[:7] + root + uleb(len(rs)) + uleb(non) + uleb(flags) + b"".join(uleb(len(r)) + r for r in rs) + tail
def obj(kind, refs, body):
    env = uleb(kind) + uleb(1) + uleb(len(refs)) + b"".join(refs) + uleb(len(body)) + body
    return blake3(b"XAX-SEM-1" + env).digest() + env
def run(name, snapshot):
    open("n.snap", "wb").write(snapshot)
    if os.path.exists("n.rec"): os.remove("n.rec")
    rc = subprocess.run(["./xc", "n.snap", "led", "led.prov", "n.rec"]).returncode
    print(f"{name}: rc={rc} record={'written' if os.path.exists('n.rec') else 'none'}")
run("unchanged rebuild", store(recs))
refd = set()
for r in recs:
    q = 33; _, q = read(r, q); k, q = read(r, q)
    refd |= {r[q + 32 * i:q + 32 * i + 32] for i in range(k)}
victim = next(i for i, r in enumerate(recs) if r[:32] != root)
run("one referenced object removed", store(recs[:victim] + recs[victim + 1:]))
extra = obj(5, [], b"\x01\x02\x03")
run("unreferenced object added", store(sorted(recs + [extra])))
run("record order swapped", store([recs[1], recs[0]] + recs[2:]))
run("record repeated", store([recs[0]] + recs))
bad = bytearray(recs[victim]); bad[-1] ^= 1
run("object bytes changed, CID kept", store(recs[:victim] + [bytes(bad)] + recs[victim + 1:]))
bad = bytearray(recs[victim]); bad[32] ^= 1
run("object kind changed, CID kept", store(recs[:victim] + [bytes(bad)] + recs[victim + 1:]))
run("root replaced in header", store(recs, root=recs[victim][:32]))
dangling = obj(5, [b"\x11" * 32], b"")
run("unreferenced object with a missing reference", store(sorted(recs + [dangling])))
# provenance negatives with a recomputed envelope CID
n, q = read(prov, 0); env = prov[q + 32:]
def penv(e): c = blake3(b"XAX-SEM-1" + e).digest(); return uleb(32 + len(e)) + c + e
def prun(name, p):
    open("n.prov", "wb").write(p)
    if os.path.exists("n.rec"): os.remove("n.rec")
    rc = subprocess.run(["./xc", "led.snap", "led", "n.prov", "n.rec"]).returncode
    print(f"{name}: rc={rc} record={'written' if os.path.exists('n.rec') else 'none'}")
prun("provenance rebuilt unchanged", penv(env))
prun("provenance CID wrong", prov[:q] + bytes([prov[q] ^ 1]) + prov[q + 1:])
refs = [env[3 + 32 * i:35 + 32 * i] for i in range(4)]; body = env[3 + 128 + 1:]
def prov_with(refs, body): return penv(env[:3] + b"".join(refs) + uleb(len(body)) + body)
prun("provenance repeats a reference index", prov_with(refs, body[:2] + body[1:2] + body[3:]))
prun("provenance form 4", prov_with(refs, b"\x04" + body[1:]))
for i, name in enumerate(("snapshot", "request", "target", "profile")):
    changed = list(refs); changed[body[1 + i]] = b"\x22" * 32
    prun(f"provenance {name} CID not of this store", prov_with(changed, body))
prun("provenance with a 5-byte producer", prov_with(refs, body[:101] + b"\x05abc d"))
os.system("grep '^producer' n.rec")
prun("provenance with a 65-byte producer", prov_with(refs, body[:101] + b"\x41" + b"a" * 65))

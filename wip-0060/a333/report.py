# report.py <report> <drv.list> : rows of a version-5 build report: F index, offset, size, frame
import struct, sys
b = open(sys.argv[1], "rb").read()
w = [x[0] for x in struct.iter_unpack("<Q", b[: len(b)//8*8])]
ver, size, nsec = w[:3]
i = 3 + 2 * nsec
n = w[i]; i += 1
fl = {}
for line in open(sys.argv[2]).read().splitlines()[1:]:
    p = line.split()
    fl[p[1]] = p[0]
rows = []
for k in range(n):
    r = w[i: i + 12]; i += 12
    cid = b"".join(x.to_bytes(8, "big") for x in r[:4]).hex()
    rows.append(dict(f=fl.get(cid, "?" + cid[:8]), off=r[4], size=r[5], frame=r[6], checks=r[7], stack=r[8], cls=r[9], bound=r[10]))
def find(off):
    for r in rows:
        if r["off"] <= off < r["off"] + r["size"]:
            return r["f"]
    return hex(off)

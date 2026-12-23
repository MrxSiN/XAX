import json, sys
d = json.load(open(sys.argv[1]))
print(d["status"])
t = 0
for m in d["maps"]:
    t += m["touched_pages"]
    mib = sorted((int(k), v) for k, v in m["mib"].items())
    # ranges of touched MiB
    rs = []
    for k, v in mib:
        if rs and k == rs[-1][1] + 1:
            rs[-1][1] = k; rs[-1][2] += v
        else:
            rs.append([k, k, v])
    desc = " ".join(f"[{a}-{b}:{v/256:.0f}M]" for a, b, v in rs)
    print(f"#{m['n']:>2} size={m['size']/2**20:>8.3f}MiB touched={m['touched_pages']*4/1024:>9.2f}MiB {desc[:700]}")
print("total touched MiB", t * 4 / 1024)

def runs(m, lo_mib):
    mib = sorted((int(k), v) for k, v in m["mib"].items())
    rs = []
    for k, v in mib:
        nz = m["nz"][str(k)]; mx = m["mx"][str(k)]
        cls = "byte" if mx < 256 else ("u32" if mx < 2**32 else "u64")
        if rs and k <= rs[-1][1] + 1 and rs[-1][3] == cls:
            r = rs[-1]; r[1] = k; r[2] += v; r[4] += nz
        else:
            rs.append([k, k, v, cls, nz])
    for a, b, v, cls, nz in rs:
        if v / 256 >= lo_mib:
            print(f"   #{m['n']} [{a}-{b}] touched={v/256:.1f}M {cls} nonzero={nz*8/2**20:.2f}M-words-bytes density={nz/(v*512):.3f}")
if len(sys.argv) > 2:
    for m in d["maps"]:
        runs(m, float(sys.argv[2]))

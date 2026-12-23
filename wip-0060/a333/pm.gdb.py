# gdb -batch -x pm.gdb.py --args <binary> <args...>; env PM_OUT = report path
import gdb, os, struct, json
gdb.execute("set pagination off")
gdb.execute("set disable-randomization on")
gdb.execute("catch syscall mmap")
gdb.execute("catch syscall munmap")
maps = []
pending = None
def reg(r): return int(gdb.parse_and_eval("$" + r)) & (2**64 - 1)
def dump():
    pid = gdb.selected_inferior().pid
    pm = os.open(f"/proc/{pid}/pagemap", os.O_RDONLY)
    out = []
    for i, (a, n) in enumerate(maps):
        pages = (n + 4095) // 4096
        chunks = {}  # MiB offset -> private written pages
        total = 0
        step = 1 << 16
        for s in range(0, pages, step):
            k = min(step, pages - s)
            b = os.pread(pm, 8 * k, 8 * (a // 4096 + s))
            for j, (e,) in enumerate(struct.iter_unpack("<Q", b)):
                if (e >> 62) & 1 or ((e >> 63) & 1 and (e >> 56) & 1):
                    total += 1
                    mb = (s + j) >> 8
                    chunks[mb] = chunks.get(mb, 0) + 1
        nz = {}; mx = {}
        mem = os.open(f"/proc/{pid}/mem", os.O_RDONLY)
        for mb, c in chunks.items():
            d = os.pread(mem, 1 << 20, a + (mb << 20))
            v = [x[0] for x in struct.iter_unpack("<Q", d)]
            nz[mb] = sum(1 for x in v if x)
            mx[mb] = max(v)
        os.close(mem)
        out.append(dict(n=i + 1, addr=a, size=n, touched_pages=total, mib=chunks, nz=nz, mx=mx))
    st = open(f"/proc/{pid}/status").read()
    hwm = [l for l in st.splitlines() if l.startswith(("VmHWM", "VmRSS", "VmPeak"))]
    json.dump(dict(maps=out, status=hwm), open(os.environ["PM_OUT"], "w"))
gdb.execute("run")
while gdb.selected_inferior().pid:
    nr = reg("orig_rax")
    ret = reg("rax")
    entry = ret == 2**64 - 38  # -ENOSYS at syscall entry
    if nr == 9:
        if entry:
            pending = reg("rsi")
        else:
            maps.append((ret, pending))
    elif nr == 11 and entry:
        dump()
        gdb.execute("delete breakpoints")
    gdb.execute("continue")

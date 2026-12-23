# env DUMP="map:MiBoffset:MiBlen:file,..." ; dumps those ranges at the first munmap
import gdb, os
gdb.execute("set pagination off")
gdb.execute("catch syscall mmap"); gdb.execute("catch syscall munmap")
maps=[]; pending=None
def reg(r): return int(gdb.parse_and_eval("$" + r)) & (2**64 - 1)
gdb.execute("run")
while gdb.selected_inferior().pid:
    nr=reg("orig_rax"); ret=reg("rax"); entry = ret == 2**64-38
    if nr == 9:
        if entry: pending = reg("rsi")
        else: maps.append(ret)
    elif nr == 11 and entry:
        inf = gdb.selected_inferior()
        for spec in os.environ["DUMP"].split(","):
            m,o,n,f = spec.split(":")
            open(f,"wb").write(bytes(inf.read_memory(maps[int(m)-1] + int(float(o)*2**20), int(float(n)*2**20))))
        gdb.execute("kill"); break
    gdb.execute("continue")

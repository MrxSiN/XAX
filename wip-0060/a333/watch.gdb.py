# env WATCH="map:MiBoffset,..." (<=4), WOUT=path ; gdb -batch -x watch.gdb.py --args bin args
import gdb, os, json
gdb.execute("set pagination off")
gdb.execute("catch syscall mmap")
want = [tuple(x.split(":")) for x in os.environ["WATCH"].split(",")]
hits = []; armed = {}; last = []
def reg(r): return int(gdb.parse_and_eval("$" + r)) & (2**64 - 1)
def onstop(ev):
    last.append(ev)
gdb.events.stop.connect(onstop)
gdb.execute("run")
maps = []; pending = None
while gdb.selected_inferior().pid:
    ev = last[-1] if last else None
    nums = [b.number for b in getattr(ev, "breakpoints", ())]
    if isinstance(ev, gdb.BreakpointEvent) and 1 in nums:
        if reg("rax") == 2**64 - 38:
            pending = reg("rsi")
        else:
            maps.append(reg("rax"))
            for w in want:
                if int(w[0]) == len(maps):
                    addr = (maps[-1] + int(float(w[1]) * 2**20)) & ~7
                    gdb.execute(f"{os.environ.get('KIND','watch')} *(unsigned long*){addr}")
                    armed[gdb.breakpoints()[-1].number] = (w, addr)
            if len(maps) == max(int(w[0]) for w in want):
                gdb.execute("delete 1")
    else:
        for num in nums:
            if num in armed:
                w, addr = armed[num]
                pc = reg("pc")
                hits.append(dict(w=":".join(w), pc=pc, value=int(gdb.parse_and_eval(f"*(unsigned long*){addr}"))))
                gdb.execute(f"delete {num}"); del armed[num]
        if not armed and len(maps) >= max(int(w[0]) for w in want):
            gdb.execute("kill"); break
    last.clear()
    gdb.execute("continue")
json.dump(hits, open(os.environ["WOUT"], "w"))

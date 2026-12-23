import os, sys, time, subprocess
# meas.py <label> <cmd...> : wall seconds, user seconds, peak RSS KiB, exit
label, cmd = sys.argv[1], sys.argv[2:]
t = time.monotonic()
pid = os.fork()
if pid == 0:
    os.execv(cmd[0], cmd)
_, status, ru = os.wait4(pid, 0)
w = time.monotonic() - t
print(f"{label} wall={w:.2f} user={ru.ru_utime:.2f} sys={ru.ru_stime:.2f} rss_kib={ru.ru_maxrss} exit={os.waitstatus_to_exitcode(status)}", flush=True)

import subprocess, time, resource
t=time.time(); r=subprocess.run(["./xc","big.snap","big.exe","big.prov","big.rec"]); print("rc",r.returncode,"wall %.2fs"%(time.time()-t),"maxrss KiB",resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)

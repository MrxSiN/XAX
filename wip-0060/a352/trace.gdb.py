import gdb,os,json,pickle,sys
sys.path.insert(0,os.environ['SD'])
from rep import rows
v,s,o=rows(os.environ['SD']+'/drv.report',os.environ['SD']+'/list.txt')
calls,sig,consts,nodes=pickle.load(open(os.environ['SD']+'/cg.pkl','rb'))
want=set(calls)
gdb.execute('set pagination off')
hits=[]
class B(gdb.Breakpoint):
    def __init__(s,a,f): super().__init__('*0x%x'%a); s.f=f
    def stop(s):
        if not hits or hits[-1]!=s.f: hits.append(s.f)
        return False
for r in o:
    if r['f'] in want: B(0x400000+r['off'],r['f'])
gdb.execute('run '+os.environ['CARGS']+' < /dev/null')
open(os.environ['GOUT'],'w').write(json.dumps(hits))

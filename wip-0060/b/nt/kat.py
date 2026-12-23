import subprocess,os,sys
from concurrent.futures import ThreadPoolExecutor as P
W=os.path.abspath('../w'); INST=os.path.abspath('../inst3'); H=os.getcwd(); os.makedirs('kat',exist_ok=True)
X31='+'*16+'[->'+'+'*128+'<]>[->'+'+'*128+'<]>[->'+'+'*128+'<]>'   # leaves 2^25 in cell 3
mx=lambda r:X31+'>'+'-'*r+'<[->'+'+'*64+'<]>'; mn=lambda r:X31+'>'+'+'*r+'<[->'+'-'*64+'<]>'
# (name, program, input, callback status, output, bad host mode)
K=[('clear -1','-[-].','',7,'',0),('clear +3','+++[-].','',0,'00',0),('max+1',mx(1)+'+','',7,'',0),('max',mx(1)+'>+.','',0,'01',0),('max-1+2',mx(2)+'++','',7,'',0),
('max-127+127',mx(128)+'+'*127+'>.','',0,'00',0),('max-127+128',mx(128)+'+'*128,'',7,'',0),('min-1',mn(0)+'-','',7,'',0),('min+1-1',mn(1)+'->.','',0,'00',0),('min+126-127',mn(126)+'-'*127,'',7,'',0),('min+127-127',mn(127)+'-'*127+'>.','',0,'00',0),
('clear max',mx(1)+'[-].','',0,'00',0),('clear min',mn(0)+'[-].','',7,'',0),('256 out','+'*256+'.','',8,'',0),('255 out','+'*255+'.','',0,'ff',0),('-1 out','-.','',8,'',0),
('left','<','',1,'',0),('left add','>+<<+','',1,'',0),('right edge','+[>+]','',1,'',0),('ovf before edge','-[-]<','',7,'',0),('echo',',.,.','00ff',0,'00ff',0),
('eof',',,','07',4,'',0),('read 256',',','',5,'',1),('read -2',',','',5,'',2),('write refused','.','',2,'',3)]
def one(j):
    name,p,i,s,o,bad,t,O=j; ext={'windows-x86_64':'exe','windows-x86_64-io':'dll','android-arm64-io':'so'}[t]; a=f'{H}/kat/{K.index((name,p,i,s,o,bad))}{t}{O}.{ext}'
    c=subprocess.run([W,'bbc.exe','compile',t,O,a,'--cells','int32'],input=p.encode(),cwd=INST,capture_output=True); assert c.returncode==0,(j,c)
    if t=='windows-x86_64':
        if bad or s==4: return None
        x=subprocess.run([W,a],input=bytes.fromhex(i),capture_output=True); w={7:4,8:5}.get(s,s); ok=x.returncode==w and (s or x.stdout.hex()==o)
    else:
        x=subprocess.run(([W,'host.exe'] if 'win' in t else ['qemu-aarch64','-L','/usr/aarch64-linux-gnu','./hosta'])+[a,i or 'z','0',str(bad)],capture_output=True); ok=(x.stdout.decode().split()+[''])[:2]==[str(s),o]
    if not ok: print('FAIL',name,t,O,x)
    return ok
J=[k+(t,O) for k in K for t in('windows-x86_64','windows-x86_64-io','android-arm64-io') for O in('-O1','-O0') if not(O=='-O0' and 'android' in t and ('+'*64 in k[1] or 'clear' in k[0]) and len(k[1])>200)]
big=[j for j in J if j[0]=='right edge']
with P(3) as ex: r=list(ex.map(one,[j for j in J if j not in big]))
r+=[one(j) for j in big]
print('ran',sum(x is not None for x in r),'ok',sum(bool(x) for x in r),'not applicable',r.count(None))

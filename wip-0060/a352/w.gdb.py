import gdb,os
gdb.execute('set pagination off')
gdb.execute('set confirm off')
gdb.execute('catch syscall write')
gdb.execute('run '+os.environ['CARGS']+' < /dev/null')
f=gdb.selected_frame()
buf=int(f.read_register('rsi')); n=int(f.read_register('rdx'))
print('BUF',hex(buf),n)
base=buf-11534336*8
print('BASE',hex(base))
open('base.txt','w').write(str(base))
gdb.execute('kill')

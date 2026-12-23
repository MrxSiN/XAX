import gdb,os
gdb.execute('set pagination off')
gdb.execute('set confirm off')
base=int(open('base.txt').read())
gdb.execute('starti '+os.environ['CARGS']+' < /dev/null')
for k in (58720257,58720264,37224454,37224458):
    gdb.execute('watch *(unsigned long*)%d'%(base+k*8))
for i in range(60):
    o=gdb.execute('continue',to_string=True)
    if 'exited' in o: print('EXIT'); break
    print(' '.join(l for l in o.splitlines() if l.startswith(('Old','New','Hardware','0x'))), hex(int(gdb.selected_frame().read_register('pc'))))

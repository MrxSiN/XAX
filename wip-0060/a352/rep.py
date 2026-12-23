import struct,sys
def rows(rp,lst):
    b=open(rp,'rb').read(); w=[x[0] for x in struct.iter_unpack('<Q',b[:len(b)//8*8])]
    ver,size,nsec=w[:3]; i=3+2*nsec; n=w[i]; i+=1
    fl={}
    for line in open(lst).read().splitlines()[1:]:
        p=line.split(); fl[p[1]]=int(p[0][1:])
    out=[]
    for k in range(n):
        r=w[i:i+12]; i+=12
        cid=b''.join(x.to_bytes(8,'big') for x in r[:4]).hex()
        out.append(dict(f=fl.get(cid,-1),off=r[4],size=r[5],frame=r[6],checks=r[7],stack=r[8],cls=r[9],bound=r[10]))
    return ver,[w[3+2*j:5+2*j] for j in range(nsec)],out

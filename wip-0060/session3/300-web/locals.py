import sys,re,base64
data=open(sys.argv[1],'rb').read()
if data[:4]!=b'\0asm': data=base64.b64decode(re.search(rb'atob\("([^"]+)"',data).group(1))
def uleb(p):
    v=s=0
    while True:
        b=data[p];p+=1;v|=(b&127)<<s;s+=7
        if b<128: return v,p
p=8
print('module bytes',len(data))
while p<len(data):
    sec=data[p];p+=1;size,p=uleb(p)
    if sec==10:
        n,q=uleb(p)
        for i in range(n):
            length,q=uleb(q); end=q+length
            groups,r=uleb(q); total=0
            for g in range(groups):
                c,r=uleb(r); r+=1; total+=c
            print('function',i,'body bytes',length,'locals',total)
            q=end
    p+=size

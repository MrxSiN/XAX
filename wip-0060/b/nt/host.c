#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#ifdef _WIN32
#include <windows.h>
#define SYM(h,n) (void*)GetProcAddress(h,n)
#else
#include <dlfcn.h>
#include <sys/mman.h>
#define SYM dlsym
#endif
static int bad;static uint8_t in[4096],out[70000];static int k,ii,n;
static int32_t io(uint32_t x,uint64_t c){if(c!=0x1122334455667788ull)return 99;if(bad==1&&x==256)return 256;if(bad==2&&x==256)return-2;if(bad==3&&x<256)return 1;if(x==256)return ii<k?in[ii++]:-1;if(x>255)exit(77);if(n<60000)out[n++]=x;return 0;}
int main(int a,char**v){if(a>4)bad=atoi(v[4]);for(char*h=v[2];h[0]&&h[1]&&h[0]!='z';h+=2){unsigned x;sscanf(h,"%2x",&x);in[k++]=x;}
 size_t S=2147246080u;
#ifdef _WIN32
 void*h=LoadLibraryA(v[1]);uint8_t*t=VirtualAlloc(0,S,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
#else
 void*h=dlopen(v[1],RTLD_NOW);if(!h)puts(dlerror());uint8_t*t=mmap(0,S,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);
#endif
 if(!h||!t)return 78;uint64_t(*f)(uint8_t*,uint64_t,void*,uint64_t)=SYM(h,"bfc_io_v1");if(!f)return 79;
 uint64_t r=f(t,0x1122334455667788ull,io,strtoul(v[3],0,10));printf("%llu ",(unsigned long long)r);for(int i=0;i<n;i++)printf("%02x",out[i]);puts("");return 0;}

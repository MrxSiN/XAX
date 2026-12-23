#include <stdio.h>
#include "interp.h"
int main(int a,char**v){static char s[1<<20];static uint8_t o[70000],in[4096];int n=0,k=0;FILE*f=fopen(v[1],"r");s[fread(s,1,sizeof s-1,f)]=0;
 for(char*h=v[4];h[0]&&h[1];h+=2){unsigned x;sscanf(h,"%2x",&x);in[k++]=x;}
 int r=interp(s,536811520,atoi(v[2]),atoi(v[3]),in,k,atoi(v[5]),atoi(v[6]),3000000,o,&n);printf("%d ",r);for(int i=0;i<n;i++)printf("%02x",o[i]);puts("");}

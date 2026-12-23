// independent reference: checked int32 cells; statuses 0,1 edge,6 budget,7 overflow,8 write range,4 end of input
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
static int interp(const char*s,uint32_t cells,int32_t init4,int start,const uint8_t*in,int nin,uint32_t budget,int eof0,long lim,uint8_t*out,int*no){
 static int m[1<<20],st[1<<20];int n=strlen(s),t=0;for(int i=0;i<n;i++){if(s[i]=='[')st[t++]=i;else if(s[i]==']'){int j=st[--t];m[i]=j;m[j]=i;}}
 enum{W=1<<20};int32_t*c=calloc(W,4);long p=start;c[4]=start?init4:0;int ii=0;uint32_t cnt=0;*no=0;int r=0;
 for(int i=0;i<n;i++){if(--lim<0||p>=W){r=-1;break;}
  switch(s[i]){
  case'+':if(c[p]==INT32_MAX){r=7;goto e;}c[p]++;break; case'-':if(c[p]==INT32_MIN){r=7;goto e;}c[p]--;break;
  case'>':if(p==(long)cells-1){r=1;goto e;}p++;break; case'<':if(!p){r=1;goto e;}p--;break;
  case'.':if(c[p]<0||c[p]>255){r=8;goto e;}out[(*no)++]=c[p];if(*no>60000){r=-1;goto e;}break;
  case',':if(ii>=nin){if(!eof0){r=4;goto e;}c[p]=0;}else c[p]=in[ii++];cnt=0;break;
  case'[':if(!c[p]){i=m[i];break;}if(budget&&cnt++>=budget){r=6;goto e;}break;
  case']':if(c[p]){i=m[i];if(budget&&cnt++>=budget){r=6;goto e;}}break;}}
 e:free(c);return r;}

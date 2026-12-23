/* scratch interpreter: bfi prog < input ; byte cells, run-length and scan folded */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned char t[1<<20];
int main(int c,char**v){FILE*f=fopen(v[1],"rb");static char s[1<<20];int n=0,ch;static struct{char o;int a;}q[1<<20];static int st[4096];int sp=0;
while((ch=getc(f))!=EOF)if(strchr("><+-.,[]",ch)&&ch)s[n++]=ch;int m=0;
for(int i=0;i<n;){char o=s[i];int j=i;if(strchr("><+-",o)){while(j<n&&s[j]==o)j++;q[m].o=o;q[m++].a=j-i;i=j;}else if(o=='['&&s[i+1]=='-'&&s[i+2]==']'){q[m++].o='0';i+=3;}else{q[m].o=o;if(o=='[')st[sp++]=m;if(o==']'){int k=st[--sp];q[m].a=k;q[k].a=m;}m++;i++;}}
unsigned char*p=t+65536;for(int i=0;i<m;i++)switch(q[i].o){case'>':p+=q[i].a;break;case'<':p-=q[i].a;break;case'+':*p+=q[i].a;break;case'-':*p-=q[i].a;break;case'0':*p=0;break;case'.':putchar(*p);break;case',':ch=getchar();*p=ch==EOF?0:ch;break;case'[':if(!*p)i=q[i].a;break;case']':if(*p)i=q[i].a;}
if(p<t+65536-64||p>t+65536+8192)fprintf(stderr,"ptr %ld\n",(long)(p-t-65536));return 0;}

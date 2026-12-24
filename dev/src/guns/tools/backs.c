/* изнанки: backs in.bin out.bin — для каждого треугольника номер встречного (нормаль наоборот) треугольника той же плоскости, который его накрывает, или -1
   in: int n; n×9 float (вершины); n int (1 — может накрывать); считается накрытым, если 3 из 4 пробных точек лежат на встречных гранях */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef float F[3];
static void sub(const float*a,const float*b,float*r){for(int i=0;i<3;i++)r[i]=a[i]-b[i];} static float dot(const float*a,const float*b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static void cr(const float*a,const float*b,float*r){r[0]=a[1]*b[2]-a[2]*b[1];r[1]=a[2]*b[0]-a[0]*b[2];r[2]=a[0]*b[1]-a[1]*b[0];}
int main(int c,char**v){FILE*f=fopen(v[1],"rb");int n;if(fread(&n,4,1,f)!=1)return 1;float*T=malloc(n*36L);if(fread(T,4,n*9L,f)!=n*9L)return 1;int*live=malloc(n*4L);if(fread(live,4,n,f)!=(size_t)n)return 1;fclose(f);
 F*N=malloc(n*sizeof(F));float lo[3]={1e9,1e9,1e9},hi[3]={-1e9,-1e9,-1e9};
 for(int i=0;i<n;i++){float*t=T+9L*i;F a,b;sub(t+3,t,a);sub(t+6,t,b);cr(a,b,N[i]);float l=sqrtf(dot(N[i],N[i]))+1e-20f;for(int k=0;k<3;k++)N[i][k]/=l;for(int j=0;j<9;j++){if(t[j]<lo[j%3])lo[j%3]=t[j];if(t[j]>hi[j%3])hi[j%3]=t[j];}}
 float S=.35f;int D[3];for(int k=0;k<3;k++){lo[k]-=.01f;D[k]=(int)((hi[k]-lo[k]+.02f)/S)+1;}long C=(long)D[0]*D[1]*D[2];int*st=calloc(C+1,4);int*it=0;
 for(int pass=0;pass<2;pass++){for(int i=0;i<n;i++){float*t=T+9L*i;int a[3],b[3];for(int k=0;k<3;k++){float m=fminf(t[k],fminf(t[3+k],t[6+k]))-.004f,M=fmaxf(t[k],fmaxf(t[3+k],t[6+k]))+.004f;a[k]=(int)fmaxf(0,(m-lo[k])/S);b[k]=(int)fminf(D[k]-1,(M-lo[k])/S);}
   for(int x=a[0];x<=b[0];x++)for(int y=a[1];y<=b[1];y++)for(int z=a[2];z<=b[2];z++){long q=((long)x*D[1]+y)*D[2]+z;if(!pass)st[q+1]++;else it[st[q]++]=i;}}
  if(!pass){for(long q=0;q<C;q++)st[q+1]+=st[q];it=malloc(st[C]*4L);}else{for(long q=C;q>0;q--)st[q]=st[q-1];st[0]=0;}}
 int*o=malloc(n*4L);static const float W[4][3]={{.3334f,.3333f,.3333f},{.8f,.1f,.1f},{.1f,.8f,.1f},{.1f,.1f,.8f}};
 for(int i=0;i<n;i++){float*t=T+9L*i;int got=0,who=-1;for(int s=0;s<4;s++){F p;for(int k=0;k<3;k++)p[k]=t[k]*W[s][0]+t[3+k]*W[s][1]+t[6+k]*W[s][2];long q=((long)((p[0]-lo[0])/S)*D[1]+(int)((p[1]-lo[1])/S))*D[2]+(int)((p[2]-lo[2])/S);int ok=0;
   for(int e=st[q];e<st[q+1]&&!ok;e++){int j=it[e];if(j==i||!live[j]||dot(N[i],N[j])>-.995f)continue;float*u=T+9L*j;F d;sub(p,u,d);if(fabsf(dot(d,N[j]))>.004f)continue;int in=1;for(int k=0;k<3&&in;k++){F a,b,x;sub(u+3*((k+1)%3),u+3*k,a);sub(p,u+3*k,b);cr(a,b,x);if(dot(x,N[j])<-1e-4f*sqrtf(dot(a,a)))in=0;}if(in){ok=1;if(who<0)who=j;}}
   got+=ok;}o[i]=got>=3?who:-1;}
 f=fopen(v[2],"wb");fwrite(o,4,n,f);fclose(f);return 0;}

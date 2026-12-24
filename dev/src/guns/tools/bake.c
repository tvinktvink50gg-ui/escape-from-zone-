/* запекание по геометрии: bake in.bin out.bin W H  (gcc -O3 -march=native -ffast-math -fopenmp -lm)
   in: int n; n×(9 поз, 9 норм, 6 новых uv, 6 старых uv, 1 материал-группа) float
   out: int m; m×(int texel; float поз3 норм3 староеuv2 группа ao_мелкая ao_крупная ребро шум1 шум2 шум3 шум_вдоль) */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef struct{float x,y,z;}V; typedef struct{V a,e1,e2,n;}T; typedef struct{float lo[3],hi[3];int l,r,s,c;}N;
static V sub(V a,V b){return (V){a.x-b.x,a.y-b.y,a.z-b.z};} static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V cr(V a,V b){return (V){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} static V nrm(V a){float l=sqrtf(dot(a,a))+1e-12f;return (V){a.x/l,a.y/l,a.z/l};}
static T*tr; static int*id; static N*nd; static int nn; static float (*ce)[3]; static int ax; static float (*tb)[6];
static int cmp(const void*a,const void*b){float d=ce[*(int*)a][ax]-ce[*(int*)b][ax];return d<0?-1:d>0;}
static int build(int s,int c){int k=nn++;N q;q.s=s;q.c=c;q.l=q.r=-1;for(int i=0;i<3;i++){q.lo[i]=1e9;q.hi[i]=-1e9;}
 for(int i=s;i<s+c;i++){T*t=tr+id[i];float p[3][3]={{t->a.x,t->a.y,t->a.z},{t->a.x+t->e1.x,t->a.y+t->e1.y,t->a.z+t->e1.z},{t->a.x+t->e2.x,t->a.y+t->e2.y,t->a.z+t->e2.z}};
  for(int j=0;j<3;j++)for(int d=0;d<3;d++){if(p[j][d]<q.lo[d])q.lo[d]=p[j][d];if(p[j][d]>q.hi[d])q.hi[d]=p[j][d];}}
 if(c>3){float best=1e30f,cut=0;int ba=-1;float cl[3]={1e9,1e9,1e9},ch[3]={-1e9,-1e9,-1e9};for(int i=s;i<s+c;i++)for(int d=0;d<3;d++){float v=ce[id[i]][d];if(v<cl[d])cl[d]=v;if(v>ch[d])ch[d]=v;}
  for(int d=0;d<3;d++){if(ch[d]-cl[d]<1e-6f)continue;enum{K=16};float lo[K][3],hi[K][3];int m[K]={0};for(int b=0;b<K;b++)for(int e=0;e<3;e++){lo[b][e]=1e9;hi[b][e]=-1e9;}float sc=K*.9999f/(ch[d]-cl[d]);   /* SAH по корзинам */
   for(int i=s;i<s+c;i++){int b=(ce[id[i]][d]-cl[d])*sc;m[b]++;for(int e=0;e<3;e++){if(tb[id[i]][e]<lo[b][e])lo[b][e]=tb[id[i]][e];if(tb[id[i]][3+e]>hi[b][e])hi[b][e]=tb[id[i]][3+e];}}
   float ra[K];int rc[K];float L[3]={1e9,1e9,1e9},Hh[3]={-1e9,-1e9,-1e9};int n=0;for(int b=K-1;b>0;b--){for(int e=0;e<3;e++){L[e]=fminf(L[e],lo[b][e]);Hh[e]=fmaxf(Hh[e],hi[b][e]);}n+=m[b];rc[b]=n;float x=Hh[0]-L[0],y=Hh[1]-L[1],z=Hh[2]-L[2];ra[b]=n?(x*y+y*z+z*x):0;}
   L[0]=L[1]=L[2]=1e9;Hh[0]=Hh[1]=Hh[2]=-1e9;n=0;for(int b=0;b<K-1;b++){for(int e=0;e<3;e++){L[e]=fminf(L[e],lo[b][e]);Hh[e]=fmaxf(Hh[e],hi[b][e]);}n+=m[b];if(!n||!rc[b+1])continue;float x=Hh[0]-L[0],y=Hh[1]-L[1],z=Hh[2]-L[2],C=(x*y+y*z+z*x)*n+ra[b+1]*rc[b+1];if(C<best){best=C;ba=d;cut=cl[d]+(b+1)/sc;}}}
  if(ba>=0){int a=s,b=s+c-1;while(a<=b){if(ce[id[a]][ba]<cut)a++;else{int t=id[a];id[a]=id[b];id[b]=t;b--;}}int h=a-s;if(h>0&&h<c){q.l=build(s,h);q.r=build(s+h,c-h);}}}nd[k]=q;return k;}
/* ближайшее попадание до tmax; возвращает t или -1 */
static float hit(V o,V d,float tmax,int*w){int st[64],sp=0;st[sp++]=0;float iv[3]={1/(d.x+(fabsf(d.x)<1e-9f?1e-9f:0)),1/(d.y+(fabsf(d.y)<1e-9f?1e-9f:0)),1/(d.z+(fabsf(d.z)<1e-9f?1e-9f:0))},oo[3]={o.x,o.y,o.z};float b=tmax;*w=-1;
 while(sp){N*q=nd+st[--sp];float t0=0,t1=b;for(int i=0;i<3;i++){float a=(q->lo[i]-oo[i])*iv[i],c=(q->hi[i]-oo[i])*iv[i];if(a>c){float z=a;a=c;c=z;}if(a>t0)t0=a;if(c<t1)t1=c;}if(t0>t1)continue;
  if(q->l<0){for(int i=q->s;i<q->s+q->c;i++){T*t=tr+id[i];V p=cr(d,t->e2);float D=dot(t->e1,p);if(fabsf(D)<1e-12f)continue;D=1/D;V s=sub(o,t->a);float u=dot(s,p)*D;if(u<0||u>1)continue;V r=cr(s,t->e1);float v=dot(d,r)*D;if(v<0||u+v>1)continue;float h=dot(t->e2,r)*D;if(h>1e-4f&&h<b){b=h;*w=id[i];}}}
  else{st[sp++]=q->l;st[sp++]=q->r;}}return *w<0?-1:b;}
static float hs(int x,int y,int z){unsigned h=x*374761393u+y*668265263u+z*2147483647u;h=(h^(h>>13))*1274126177u;return ((h^(h>>16))&0xffff)/65535.f;}
static float vn(float x,float y,float z){int X=floorf(x),Y=floorf(y),Z=floorf(z);x-=X;y-=Y;z-=Z;x=x*x*(3-2*x);y=y*y*(3-2*y);z=z*z*(3-2*z);float r=0;for(int i=0;i<8;i++)r+=hs(X+(i&1),Y+((i>>1)&1),Z+(i>>2))*((i&1)?x:1-x)*(((i>>1)&1)?y:1-y)*((i>>2)?z:1-z);return r;}
static float fb(float x,float y,float z,int o){float s=0,a=.5f,n=0;for(int i=0;i<o;i++){s+=a*vn(x,y,z);n+=a;a*=.5f;x=x*2.03f+17.1f;y=y*2.03f+5.3f;z=z*2.03f+9.7f;}return s/n;}
int main(int c,char**v){FILE*f=fopen(v[1],"rb");int n;fread(&n,4,1,f);float*I=malloc(n*31*4L);fread(I,4,n*31L,f);fclose(f);int W=atoi(v[3]),H=atoi(v[4]);
 tr=malloc(n*sizeof(T));id=malloc(n*4);nd=malloc((2*n+2)*sizeof(N));ce=malloc(n*12L);
 for(int i=0;i<n;i++){float*q=I+i*31;V a={q[0],q[1],q[2]},b={q[3],q[4],q[5]},d={q[6],q[7],q[8]};tr[i]=(T){a,sub(b,a),sub(d,a)};tr[i].n=nrm(cr(tr[i].e1,tr[i].e2));id[i]=i;ce[i][0]=(a.x+b.x+d.x)/3;ce[i][1]=(a.y+b.y+d.y)/3;ce[i][2]=(a.z+b.z+d.z)/3;}
 tb=malloc(n*24L);for(int i=0;i<n;i++){float*q=I+i*31;for(int d=0;d<3;d++){tb[i][d]=fminf(q[d],fminf(q[3+d],q[6+d]));tb[i][3+d]=fmaxf(q[d],fmaxf(q[3+d],q[6+d]));}} float*ce0=malloc(n*12L);memcpy(ce0,ce,n*12L);build(0,n);
 if(!W){float*o=malloc(n*4L); /* режим «видимость»: открытость каждой грани */
  #pragma omp parallel for schedule(dynamic,256)
  for(int i=0;i<n;i++){V g=tr[i].n,up=fabsf(g.y)<.9f?(V){0,1,0}:(V){1,0,0},s=nrm(cr(up,g)),r=cr(g,s);int w;float best=0;
   for(int m=0;m<28;m++){int q=0,e=m;while(e>6-q){e-=7-q;q++;}float b0=(q+.33f)/7,b1=(e+.33f)/7;int k=0;V p={tr[i].a.x+tr[i].e1.x*b0+tr[i].e2.x*b1+g.x*.01f,tr[i].a.y+tr[i].e1.y*b0+tr[i].e2.y*b1+g.y*.01f,tr[i].a.z+tr[i].e1.z*b0+tr[i].e2.z*b1+g.z*.01f};   /* среднее по сетке точек: середина большой грани бывает под заклёпкой, край мелкой — видеть небо сквозь окно */
    for(int l=0;l<32;l++){float z=sqrtf(1-(l+.5f)/32),q2=sqrtf(1-z*z),an=l*2.399963f,x=cosf(an)*q2,y=sinf(an)*q2;V d={s.x*x+r.x*y+g.x*z,s.y*x+r.y*y+g.y*z,s.z*x+r.z*y+g.z*z};if(hit(p,d,60.f,&w)<0)k++;}best+=k/32.f/28;}o[i]=best;}
  f=fopen(v[2],"wb");fwrite(o,4,n,f);fclose(f);return 0;}
 long A=(long)W*H;int*own=malloc(A*4);float*wt=malloc(A*8);for(long i=0;i<A;i++)own[i]=-1;
 for(int i=0;i<n;i++){float*u=I+i*31+18;float x0=u[0]*W,y0=u[1]*H,x1=u[2]*W,y1=u[3]*H,x2=u[4]*W,y2=u[5]*H;float D=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0);if(fabsf(D)<1e-9f)continue;
  int a=floorf(fminf(x0,fminf(x1,x2)))-1,b=ceilf(fmaxf(x0,fmaxf(x1,x2)))+1,p=floorf(fminf(y0,fminf(y1,y2)))-1,q=ceilf(fmaxf(y0,fmaxf(y1,y2)))+1;if(a<0)a=0;if(p<0)p=0;if(b>W)b=W;if(q>H)q=H;
  for(int y=p;y<q;y++)for(int x=a;x<b;x++){float X=x+.5f-x0,Y=y+.5f-y0,w1=(X*(y2-y0)-(x2-x0)*Y)/D,w2=((x1-x0)*Y-X*(y1-y0))/D;long k=(long)y*W+x;float e=1e-4f;
   int in=w1>=-e&&w2>=-e&&w1+w2<=1+e; if(!in)continue; own[k]=i;wt[2*k]=w1;wt[2*k+1]=w2;}}
 long m=0;for(long i=0;i<A;i++)if(own[i]>=0)m++;float*O=malloc(m*17*4L);long j=0;for(long i=0;i<A;i++)if(own[i]>=0){((int*)O)[j*17]=i;j++;}
 #pragma omp parallel for schedule(dynamic,4096)
 for(long k=0;k<m;k++){float*o=O+k*17;long t=((int*)o)[0];int i=own[t];float*q=I+i*31,w1=wt[2*t],w2=wt[2*t+1],w0=1-w1-w2;
  for(int d=0;d<3;d++){o[1+d]=q[d]*w0+q[3+d]*w1+q[6+d]*w2;o[4+d]=q[9+d]*w0+q[12+d]*w1+q[15+d]*w2;}
  o[7]=q[24]*w0+q[26]*w1+q[28]*w2;o[8]=q[25]*w0+q[27]*w1+q[29]*w2;o[9]=q[30];V p={o[1],o[2],o[3]},g=tr[i].n;V up=fabsf(g.y)<.9f?(V){0,1,0}:(V){1,0,0},s=nrm(cr(up,g)),r=cr(g,s);
  o[13]=fb(p.x*.55f,p.y*.55f,p.z*.55f,4);o[14]=fb(p.x*2.6f+31,p.y*2.6f,p.z*2.6f,4);o[15]=vn(p.x*26,p.y*26,p.z*26)*.6f+vn(p.x*55,p.y*55,p.z*55)*.4f;o[16]=fb(p.x*14,p.y*14,p.z*.5f,3);
  {long tx=t%W,ty=t/W,b=(ty&~1L)*W+(tx&~1L);if(b!=t&&own[b]>=0&&own[b]==i){o[10]=-1;continue;}} /* лучи — в одной точке из четырёх, соседи берут её */
  float a1=0,a2=0,ed=0;float ph=hs(t%W,t/W,7)*6.2832f,jt=hs(t%W,t/W,11);int R=22;
  for(int l=0;l<R;l++){float z=sqrtf(1-(l+jt)/R),q2=sqrtf(1-z*z),an=ph+l*2.399963f,x=cosf(an)*q2,y=sinf(an)*q2;V d={s.x*x+r.x*y+g.x*z,s.y*x+r.y*y+g.y*z,s.z*x+r.z*y+g.z*z};int w;V oo={p.x+g.x*.004f,p.y+g.y*.004f,p.z+g.z*.004f};
   float h=hit(oo,d,4.f,&w);if(w>=0){a2+=1-h/4.f;if(h<.5f)a1+=1-h/.5f;}
   V d2={s.x*x+r.x*y-g.x*z,s.y*x+r.y*y-g.y*z,s.z*x+r.z*y-g.z*z},o2={p.x-g.x*.006f,p.y-g.y*.006f,p.z-g.z*.006f};h=hit(o2,d2,.11f,&w);if(w>=0){float dn=dot(tr[w].n,g);if(dn>-.6f&&dn<.93f)ed+=1-h/.11f;}}
  o[10]=1-a1/R;o[11]=1-a2/R;o[12]=ed/R;}
 {long*ix=malloc(A*8);for(long k=0;k<m;k++)ix[((int*)O)[k*17]]=k;for(long k=0;k<m;k++){float*o=O+k*17;if(o[10]<0){long t=((int*)o)[0],b=(t/W&~1L)*W+(t%W&~1L);float*q=O+ix[b]*17;o[10]=q[10];o[11]=q[11];o[12]=q[12];}}}
 f=fopen(v[2],"wb");int mm=m;fwrite(&mm,4,1,f);fwrite(O,4,m*17L,f);fclose(f);return 0;}

// растеризатор «фильма от первого лица»: треугольники в системе глаз (x вправо, y вверх, −z вперёд, метры), свет — как human.fsh
// gcc -O3 -march=native -ffast-math -shared -fPIC -o /tmp/film.so film.c -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct {float x,y,z,u,v,nx,ny,nz,a;} V;
static inline float cl(float v,float a,float b){return v<a?a:v>b?b:v;}
/* P — [n*3][9] место, развёртка, нормаль, затенение вершины; col — цвет [H][W][3], dep — глубина (1/z); f — фокус в точках; par: tint3, gloss, wrap, cull(0/1/-1), bump */
void draw(const float*P,int n,const unsigned char*T,int tw,int th,float*col,float*dep,int*idb,int W,int H,float f,const float*par,int id){
  const float NZ=.02f; float L0[3]={.2f,1,-.7f},L1[3]={-.2f,1,.7f}; float q=sqrtf(1.53f); for(int i=0;i<3;i++){L0[i]/=q;L1[i]/=q;}
  float cx=W*.5f,cy=H*.5f;
  #pragma omp parallel for schedule(dynamic,256) if(0)
  for(int t=0;t<n;t++){ const V*s=(const V*)(P+t*27); V o[4]; int m=0;
    for(int i=0;i<3;i++){ V a=s[i],b=s[(i+1)%3]; int ia=-a.z>NZ,ib=-b.z>NZ; if(ia)o[m++]=a; if(ia!=ib){ float k=(-NZ-a.z)/(b.z-a.z); V c; float*pc=(float*)&c,*pa=(float*)&a,*pb=(float*)&b; for(int j=0;j<9;j++)pc[j]=pa[j]+(pb[j]-pa[j])*k; o[m++]=c; } }
    for(int e=2;e<m;e++){ V v[3]={o[0],o[e-1],o[e]}; float X[3],Y[3],Z[3]; for(int i=0;i<3;i++){ Z[i]=-1/v[i].z; X[i]=cx+v[i].x*Z[i]*f; Y[i]=cy-v[i].y*Z[i]*f; }
      float ar=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]); if(fabsf(ar)<1e-6f)continue; int back=ar>0; if(par[5]>0?back:par[5]<0?!back:0)continue;
      int x0=(int)cl(floorf(fminf(X[0],fminf(X[1],X[2]))),0,W-1),x1=(int)cl(ceilf(fmaxf(X[0],fmaxf(X[1],X[2]))),0,W-1),y0=(int)cl(floorf(fminf(Y[0],fminf(Y[1],Y[2]))),0,H-1),y1=(int)cl(ceilf(fmaxf(Y[0],fmaxf(Y[1],Y[2]))),0,H-1); float ia=1/ar;
      for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){ float px=x+.5f,py=y+.5f; float w1=((px-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(py-Y[0]))*ia,w2=((X[1]-X[0])*(py-Y[0])-(px-X[0])*(Y[1]-Y[0]))*ia,w0=1-w1-w2; if(w0<0||w1<0||w2<0)continue;
        float iz=w0*Z[0]+w1*Z[1]+w2*Z[2]; int k=y*W+x; if(iz<=dep[k])continue; float z=1/iz,b0=w0*Z[0]*z,b1=w1*Z[1]*z,b2=w2*Z[2]*z; float A[9]; for(int j=0;j<9;j++)A[j]=((float*)&v[0])[j]*b0+((float*)&v[1])[j]*b1+((float*)&v[2])[j]*b2;
        float tu=A[3]-floorf(A[3]),tv=A[4]-floorf(A[4]); float fx=tu*tw-.5f,fy=tv*th-.5f; int ix=(int)floorf(fx),iy=(int)floorf(fy); fx-=ix;fy-=iy; float c[4]; int ax=(ix+tw)%tw,bx=(ix+1+tw)%tw,ay=(iy+th)%th,by=(iy+1+th)%th; for(int j=0;j<4;j++)c[j]=(T[(ay*tw+ax)*4+j]*(1-fx)+T[(ay*tw+bx)*4+j]*fx)*(1-fy)+(T[(by*tw+ax)*4+j]*(1-fx)+T[(by*tw+bx)*4+j]*fx)*fy; if(c[3]<26)continue;
        float l=1/sqrtf(A[5]*A[5]+A[6]*A[6]+A[7]*A[7]+1e-12f),nx=A[5]*l,ny=A[6]*l,nz=A[7]*l; float vl=1/sqrtf(A[0]*A[0]+A[1]*A[1]+A[2]*A[2]),vx=-A[0]*vl,vy=-A[1]*vl,vz=-A[2]*vl;
        float d0=L0[0]*nx+L0[1]*ny+L0[2]*nz,d1=L1[0]*nx+L1[1]*ny+L1[2]*nz,li=fminf(1,(fmaxf(0,d0)+fmaxf(0,d1))*.6f+.4f); float sp=0; for(int h=0;h<2;h++){ float*L=h?L1:L0; float hx=L[0]+vx,hy=L[1]+vy,hz=L[2]+vz,hl=1/sqrtf(hx*hx+hy*hy+hz*hz),dd=fmaxf(0,(hx*nx+hy*ny+hz*nz)*hl); sp+=powf(dd,22)*(h?.6f:1); } float rim=powf(1-fmaxf(0,nx*vx+ny*vy+nz*vz),4);
        float g=(sp+rim*.35f)*par[3]*255; dep[k]=iz; idb[k]=id; for(int j=0;j<3;j++)col[k*3+j]=(c[j]*li*par[j]+g)*A[8]; } } } }

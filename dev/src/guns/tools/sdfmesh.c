// треугольники → поле расстояний со знаком на сетке. gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o /tmp/sdfmesh.so sdfmesh.c -lm
// расстояние точное в полосе band клеток
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef float f;
static inline f d3(const f*a,const f*b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static f tri2(const f*p,const f*a,const f*b,const f*c){f ab[3],ac[3],ap[3],q[3];for(int i=0;i<3;i++){ab[i]=b[i]-a[i];ac[i]=c[i]-a[i];ap[i]=p[i]-a[i];}
  f d1=d3(ab,ap),d2=d3(ac,ap),v=0,w=0;if(d1<=0&&d2<=0){v=w=0;goto e;}{f bp[3];for(int i=0;i<3;i++)bp[i]=p[i]-b[i];f d_3=d3(ab,bp),d4=d3(ac,bp);if(d_3>=0&&d4<=d_3){v=1;w=0;goto e;}
  f vc=d1*d4-d_3*d2;if(vc<=0&&d1>=0&&d_3<=0){v=d1/(d1-d_3);w=0;goto e;}f cp[3];for(int i=0;i<3;i++)cp[i]=p[i]-c[i];f d5=d3(ab,cp),d6=d3(ac,cp);if(d6>=0&&d5<=d6){v=0;w=1;goto e;}
  f vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0){v=0;w=d2/(d2-d6);goto e;}f va=d_3*d6-d5*d4;if(va<=0&&(d4-d_3)>=0&&(d5-d6)>=0){w=(d4-d_3)/((d4-d_3)+(d5-d6));v=1-w;goto e;}
  f dn=1.f/(va+vb+vc);v=vb*dn;w=vc*dn;}
 e:for(int i=0;i<3;i++)q[i]=p[i]-(a[i]+ab[i]*v+ac[i]*w);return d3(q,q);}
static f wind(const f*T,int n,const f*p){f s=0;
#pragma omp simd reduction(+:s)
  for(int t=0;t<n;t++){const f*q=T+9*t;f ax=q[0]-p[0],ay=q[1]-p[1],az=q[2]-p[2],bx=q[3]-p[0],by=q[4]-p[1],bz=q[5]-p[2],cx=q[6]-p[0],cy=q[7]-p[1],cz=q[8]-p[2];
    f la=sqrtf(ax*ax+ay*ay+az*az),lb=sqrtf(bx*bx+by*by+bz*bz),lc=sqrtf(cx*cx+cy*cy+cz*cz),d=ax*(by*cz-bz*cy)-ay*(bx*cz-bz*cx)+az*(bx*cy-by*cx),e=la*lb*lc+(ax*bx+ay*by+az*bz)*lc+(bx*cx+by*cy+bz*cz)*la+(cx*ax+cy*ay+cz*az)*lb;s+=atan2f(d,e);}
  return s*0.15915494f;}
// знак — по телесному углу (обобщённое число оборотов): дыры и открытые торцы затягиваются сами
void sdf(const f*T,int n,const f*lo,f h,const int*N,int band,f*out){long X=N[0],Y=N[1],Z=N[2],M=X*Y*Z;f big=(band+.5f)*h;
#pragma omp parallel for
  for(long i=0;i<M;i++)out[i]=big*big;
#pragma omp parallel for schedule(dynamic,8)
  for(long x=0;x<X;x++)for(int t=0;t<n;t++){const f*a=T+9*t,*b=a+3,*c=a+6;f mn[3],mx[3];for(int i=0;i<3;i++){mn[i]=fminf(a[i],fminf(b[i],c[i]))-big;mx[i]=fmaxf(a[i],fmaxf(b[i],c[i]))+big;}
    f px=lo[0]+x*h;if(px<mn[0]||px>mx[0])continue;int y0=ceilf((mn[1]-lo[1])/h),y1=floorf((mx[1]-lo[1])/h),z0=ceilf((mn[2]-lo[2])/h),z1=floorf((mx[2]-lo[2])/h);if(y0<0)y0=0;if(z0<0)z0=0;if(y1>Y-1)y1=Y-1;if(z1>Z-1)z1=Z-1;
    for(int y=y0;y<=y1;y++)for(int z=z0;z<=z1;z++){f p[3]={px,lo[1]+y*h,lo[2]+z*h},d=tri2(p,a,b,c);f*o=out+(x*Y+y)*Z+z;if(d<*o)*o=d;}}
  long cx=X/4+1,cy=Y/4+1,cz=Z/4+1;f*cw=malloc(cx*cy*cz*sizeof(f));
#pragma omp parallel for schedule(dynamic,1)
  for(long x=0;x<cx;x++)for(long y=0;y<cy;y++)for(long z=0;z<cz;z++){f p[3]={lo[0]+x*4*h,lo[1]+y*4*h,lo[2]+z*4*h};cw[(x*cy+y)*cz+z]=wind(T,n,p);}
  f nb=big*big*.999f;
#pragma omp parallel for schedule(dynamic,1)
  for(long x=0;x<X;x++)for(long y=0;y<Y;y++)for(long z=0;z<Z;z++){f*o=out+(x*Y+y)*Z+z;f w;if(*o<nb){f p[3]={lo[0]+x*h,lo[1]+y*h,lo[2]+z*h};w=wind(T,n,p);}else w=cw[(((x+2)/4<cx?(x+2)/4:cx-1)*cy+((y+2)/4<cy?(y+2)/4:cy-1))*cz+((z+2)/4<cz?(z+2)/4:cz-1)];f d=sqrtf(*o);*o=w>.5f?-d:d;}
  free(cw);}

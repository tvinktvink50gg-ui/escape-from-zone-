#include <stdlib.h>
#include <string.h>
// сетка 1/4 блока: o — занято; игрок 3×3×8 (0,75×0,75×2) — чуть толще настоящего? нет: 2×2×7 (0,5×0,5×1,75) — тоньше, проверка с запасом
#define O(x,y,z) o[((size_t)(y)*nz+(z))*nx+(x)]
static int fits(const unsigned char*o,int nx,int ny,int nz,int x,int y,int z){ if(x<0||z<0||x+1>=nx||z+1>=nz||y<0||y+6>=ny) return 0; for(int k=0;k<7;k++) if(O(x,y+k,z)|O(x+1,y+k,z)|O(x,y+k,z+1)|O(x+1,y+k,z+1)) return 0; return 1; }
static int stand(const unsigned char*o,int nx,int ny,int nz,int x,int y,int z){ if(!fits(o,nx,ny,nz,x,y,z)) return 0; return y==0||(O(x,y-1,z)|O(x+1,y-1,z)|O(x,y-1,z+1)|O(x+1,y-1,z+1)); }
// air — остаток полёта (в четвертях): прыжок +5 (1,25 блока), до 15 вбок
long climb(const unsigned char*o,int nx,int ny,int nz,const int*s,int ns,signed char*b){ size_t N=(size_t)nx*ny*nz; memset(b,-1,N); size_t cap=1<<26,h=0,t=0; int*q=malloc(cap*sizeof(int)*1); 
 #define P(x,y,z,a) do{ size_t i_=((size_t)(y)*nz+(z))*nx+(x); if(b[i_]<(a)){ b[i_]=(a); q[t&(cap-1)]=(int)i_; t++; } }while(0)
 for(int i=0;i<ns;i++) P(s[i*3],s[i*3+1],s[i*3+2],16);
 while(h<t){ size_t i=q[h&(cap-1)]; h++; int x=i%nx,z=i/nx%nz,y=i/nx/nz,a=b[i]; if(stand(o,nx,ny,nz,x,y,z)){ a=16; b[i]=16; int k; for(k=1;k<=5;k++){ if(!fits(o,nx,ny,nz,x,y+k,z)) break; P(x,y+k,z,15);} }
  else if(fits(o,nx,ny,nz,x,y-1,z)) P(x,y-1,z,a);
  if(a>0){ static const int d[8][2]={{1,0},{-1,0},{0,1},{0,-1},{1,1},{1,-1},{-1,1},{-1,-1}}; for(int k=0;k<8;k++){ int X=x+d[k][0],Z=z+d[k][1]; if(fits(o,nx,ny,nz,X,y,Z)) P(X,y,Z,a-1); } } }
 free(q); return (long)t; }

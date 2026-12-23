/* запекание лица: раскладка → грани, свет купола с затенением, шум в объёме.  gcc -O3 -march=native -ffast-math -shared -fPIC */
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef float f; typedef unsigned u;
void uvr(const f*t,int n,int W,int H,int*id,f*b){ for(int i=0;i<W*H;i++)id[i]=-1;
 for(int k=0;k<n;k++){const f*q=t+k*6; f x0=q[0]*W,y0=q[1]*H,x1=q[2]*W,y1=q[3]*H,x2=q[4]*W,y2=q[5]*H,d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0); if(fabsf(d)<1e-9)continue;
  int a=floorf(fminf(x0,fminf(x1,x2))),c=ceilf(fmaxf(x0,fmaxf(x1,x2))),e=floorf(fminf(y0,fminf(y1,y2))),g=ceilf(fmaxf(y0,fmaxf(y1,y2))); if(a<0)a=0;if(e<0)e=0;if(c>=W)c=W-1;if(g>=H)g=H-1;
  for(int y=e;y<=g;y++)for(int x=a;x<=c;x++){f px=x+.5f,py=y+.5f,w1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/d,w2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/d,w0=1-w1-w2; if(w0<-.004f||w1<-.004f||w2<-.004f)continue; int o=y*W+x; id[o]=k;b[o*2]=w1;b[o*2+1]=w2;}}}
/* P,N — m точек; D — nd направлений с весом (4 числа); R — сторона карты глубины; out — сумма w·cos по видимым, tot — по всем */
void sky(const f*T,int n,const f*P,const f*N,int m,const f*D,int nd,int R,f half,f bias,f*out,f*tot){ f*z=malloc(sizeof(f)*R*R); memset(out,0,sizeof(f)*m);memset(tot,0,sizeof(f)*m); f S=R/(2*half);
 for(int k=0;k<nd;k++){const f*d=D+k*4; f ux,uy,uz; if(fabsf(d[1])<.9f){ux=d[2];uy=0;uz=-d[0];}else{ux=0;uy=-d[2];uz=d[1];} f l=1/sqrtf(ux*ux+uy*uy+uz*uz);ux*=l;uy*=l;uz*=l; f vx=d[1]*uz-d[2]*uy,vy=d[2]*ux-d[0]*uz,vz=d[0]*uy-d[1]*ux;
  for(int i=0;i<R*R;i++)z[i]=-1e9;
  for(int t=0;t<n;t++){f X[3],Y[3],Z[3];for(int j=0;j<3;j++){const f*p=T+t*9+j*3;X[j]=(p[0]*ux+p[1]*uy+p[2]*uz+half)*S;Y[j]=(p[0]*vx+p[1]*vy+p[2]*vz+half)*S;Z[j]=p[0]*d[0]+p[1]*d[1]+p[2]*d[2];}
   f dd=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]); if(fabsf(dd)<1e-9)continue; int a=fminf(X[0],fminf(X[1],X[2])),c=fmaxf(X[0],fmaxf(X[1],X[2]))+1,e=fminf(Y[0],fminf(Y[1],Y[2])),g=fmaxf(Y[0],fmaxf(Y[1],Y[2]))+1;if(a<0)a=0;if(e<0)e=0;if(c>=R)c=R-1;if(g>=R)g=R-1;
   for(int y=e;y<=g;y++)for(int x=a;x<=c;x++){f px=x+.5f,py=y+.5f,w1=((px-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(py-Y[0]))/dd,w2=((X[1]-X[0])*(py-Y[0])-(px-X[0])*(Y[1]-Y[0]))/dd,w0=1-w1-w2;if(w0<0||w1<0||w2<0)continue;f q=w0*Z[0]+w1*Z[1]+w2*Z[2];if(q>z[y*R+x])z[y*R+x]=q;}}
  for(int i=0;i<m;i++){const f*p=P+i*3,*q=N+i*3; f c=q[0]*d[0]+q[1]*d[1]+q[2]*d[2]; if(c<=0)continue; c*=d[3]; tot[i]+=c; f x=(p[0]*ux+p[1]*uy+p[2]*uz+half)*S-.5f,y=(p[0]*vx+p[1]*vy+p[2]*vz+half)*S-.5f,h=p[0]*d[0]+p[1]*d[1]+p[2]*d[2]+bias; int xi=floorf(x),yi=floorf(y); if(xi<0||yi<0||xi>=R-1||yi>=R-1){out[i]+=c;continue;} f fx=x-xi,fy=y-yi; const f*r=z+yi*R+xi;
   out[i]+=c*((h>=r[0])*(1-fx)*(1-fy)+(h>=r[1])*fx*(1-fy)+(h>=r[R])*(1-fx)*fy+(h>=r[R+1])*fx*fy);}}
 free(z);}
static u hs(int x,int y,int z,int s){u h=x*374761393u+y*668265263u+z*2147483647u+s*1274126177u;h=(h^(h>>13))*1274126177u;return h^(h>>16);}
static f r1(u h){return (h&0xffffff)/16777216.f;}
void vn(const f*P,int m,f fr,int s,int oct,f*o){for(int i=0;i<m;i++){f a=1,t=0,A=0,F=fr;for(int k=0;k<oct;k++){f x=P[i*3]*F,y=P[i*3+1]*F,z=P[i*3+2]*F;int X=floorf(x),Y=floorf(y),Z=floorf(z);x-=X;y-=Y;z-=Z;x=x*x*(3-2*x);y=y*y*(3-2*y);z=z*z*(3-2*z);f v=0;for(int j=0;j<8;j++)v+=r1(hs(X+(j&1),Y+(j>>1&1),Z+(j>>2),s+k))*((j&1)?x:1-x)*((j>>1&1)?y:1-y)*((j>>2)?z:1-z);t+=v*a;A+=a;a*=.5f;F*=2.03f;}o[i]=t/A;}}
/* ячейки: расстояние до ближайшей точки (поры) */
void cell(const f*P,int m,f fr,int s,f*o){for(int i=0;i<m;i++){f x=P[i*3]*fr,y=P[i*3+1]*fr,z=P[i*3+2]*fr;int X=floorf(x),Y=floorf(y),Z=floorf(z);f b=9;for(int a=-1;a<2;a++)for(int c=-1;c<2;c++)for(int e=-1;e<2;e++){u h=hs(X+a,Y+c,Z+e,s);f dx=X+a+r1(h)-x,dy=Y+c+r1(h*31+7)-y,dz=Z+e+r1(h*131+3)-z,d=dx*dx+dy*dy+dz*dz;if(d<b)b=d;}o[i]=sqrtf(b);}}

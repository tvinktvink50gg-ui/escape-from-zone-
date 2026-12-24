// мини-растеризатор: tris.bin (n, затем n*3*(x y z u v nx ny nz) + n флагов свечения) + tex.rgb → out.ppm
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
typedef struct{float x,y,z,u,v,nx,ny,nz;}V;
int main(int c,char**a){
  int W=atoi(a[3]),H=atoi(a[4]),TW=atoi(a[6]),TH=atoi(a[7]);
  float ex=atof(a[8]),ey=atof(a[9]),ez=atof(a[10]),tx=atof(a[11]),ty=atof(a[12]),tz=atof(a[13]),fov=atof(a[14]);int cull=c>15?atoi(a[15]):0;
  FILE*f=fopen(a[1],"rb");int n;fread(&n,4,1,f);V*v=malloc(sizeof(V)*3*n);fread(v,sizeof(V),3*n,f);unsigned char*gl=malloc(n);fread(gl,1,n,f);fclose(f);
  unsigned char*T=malloc(TW*TH*4);f=fopen(a[5],"rb");fread(T,1,TW*TH*4,f);fclose(f);
  float fx=tx-ex,fy=ty-ey,fz=tz-ez,l=sqrtf(fx*fx+fy*fy+fz*fz);fx/=l;fy/=l;fz/=l;
  float rx=-fz,ry=0,rz=fx;l=sqrtf(rx*rx+rz*rz);rx/=l;rz/=l; // right = f x up(0,1,0)
  float ux=ry*fz-rz*fy,uy=rz*fx-rx*fz,uz=rx*fy-ry*fx;
  float F=(H/2)/tanf(fov*M_PI/360);
  float*Z=malloc(W*H*4);unsigned char*O=malloc(W*H*3);
  for(int i=0;i<W*H;i++){Z[i]=1e9;O[3*i]=255;O[3*i+1]=255;O[3*i+2]=255;}
  int hand=getenv("RLIGHT")!=NULL;float L[3]={0.35,0.8,0.5};l=sqrtf(0.35*0.35+0.64+0.25);for(int k=0;k<3;k++)L[k]/=l;
  for(int t=0;t<n;t++){
    float sx[3],sy[3],sd[3];int ok=1;
    for(int k=0;k<3;k++){V*p=&v[3*t+k];float dx=p->x-ex,dy=p->y-ey,dz=p->z-ez;
      float d=dx*fx+dy*fy+dz*fz;if(d<0.05){ok=0;break;}
      sx[k]=W/2+F*(dx*rx+dy*ry+dz*rz)/d;sy[k]=H/2-F*(dx*ux+dy*uy+dz*uz)/d;sd[k]=d;}
    if(!ok)continue;
    float area=(sx[1]-sx[0])*(sy[2]-sy[0])-(sx[2]-sx[0])*(sy[1]-sy[0]);if(fabsf(area)<1e-9)continue;if((cull==1||cull==-1)&&area*cull<0)continue;
    int x0=floorf(fminf(sx[0],fminf(sx[1],sx[2]))),x1=ceilf(fmaxf(sx[0],fmaxf(sx[1],sx[2])));
    int y0=floorf(fminf(sy[0],fminf(sy[1],sy[2]))),y1=ceilf(fmaxf(sy[0],fmaxf(sy[1],sy[2])));
    if(x0<0)x0=0;if(y0<0)y0=0;if(x1>W-1)x1=W-1;if(y1>H-1)y1=H-1;
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
      float px=x+.5f,py=y+.5f;
      float w0=((sx[1]-px)*(sy[2]-py)-(sx[2]-px)*(sy[1]-py))/area;
      float w1=((sx[2]-px)*(sy[0]-py)-(sx[0]-px)*(sy[2]-py))/area;
      float w2=1-w0-w1;if(w0<0||w1<0||w2<0)continue;
      float iz=w0/sd[0]+w1/sd[1]+w2/sd[2];float d=1/iz;if(d>=Z[y*W+x])continue;
      V*A=&v[3*t],*B=A+1,*C=A+2;
      float uu=(w0*A->u/sd[0]+w1*B->u/sd[1]+w2*C->u/sd[2])*d,vv=(w0*A->v/sd[0]+w1*B->v/sd[1]+w2*C->v/sd[2])*d;
      int tu=(int)(uu*TW),tv=(int)(vv*TH);if(tu<0)tu=0;if(tu>=TW)tu=TW-1;if(tv<0)tv=0;if(tv>=TH)tv=TH-1;
      if(T[4*(tv*TW+tu)+3]<128)continue;
      float nx=w0*A->nx+w1*B->nx+w2*C->nx,ny=w0*A->ny+w1*B->ny+w2*C->ny,nz=w0*A->nz+w1*B->nz+w2*C->nz;
      l=sqrtf(nx*nx+ny*ny+nz*nz)+1e-9;float dl=(nx*L[0]+ny*L[1]+nz*L[2])/l;if(cull){if(dl<0)dl=0;}else dl=fabsf(dl);
      float sh=gl[t]?1.0f:0.45f+0.55f*dl;if(hand&&!gl[t]){float a0=(-.62f*nx+.72f*ny+.36f*nz)/l,a1=(.62f*nx+.55f*ny+.50f*nz)/l;sh=.4f+.6f*((a0>0?a0:0)+(a1>0?a1:0));if(sh>1)sh=1;}   /* RLIGHT=1 — свет рук из stalrefit GunGpu */
      Z[y*W+x]=d;for(int k=0;k<3;k++){float cc=T[4*(tv*TW+tu)+k]*sh;O[3*(y*W+x)+k]=cc>255?255:cc;}
    }}
  f=fopen(a[2],"wb");fprintf(f,"P6 %d %d 255\n",W,H);fwrite(O,1,W*H*3,f);fclose(f);return 0;}

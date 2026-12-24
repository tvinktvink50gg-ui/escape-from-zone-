#include <math.h>
// для каждой вершины: взвешенная сумма видимого неба
void ao(int nv,const float*V,const float*N,int nt,const float*T,int ns,const float*S,const float*B,float*out){
 float*A=(float*)T; 
 for(int i=0;i<nv;i++){ float L=0,W=0; const float*p=V+3*i,*n=N+3*i;
  for(int k=0;k<ns;k++){ const float*d=S+3*k; float c=n[0]*d[0]+n[1]*d[1]+n[2]*d[2]; if(c<=.05f) continue; float o[3]={p[0]+n[0]*.06f+d[0]*.03f,p[1]+n[1]*.06f+d[1]*.03f,p[2]+n[2]*.06f+d[2]*.03f}; float best=1e9f;
   for(int t=0;t<nt;t++){ const float*a=A+9*t,*e1=a+3,*e2=a+6; float hx=d[1]*e2[2]-d[2]*e2[1],hy=d[2]*e2[0]-d[0]*e2[2],hz=d[0]*e2[1]-d[1]*e2[0]; float det=e1[0]*hx+e1[1]*hy+e1[2]*hz; if(fabsf(det)<1e-9f) continue; float iv=1/det,sx=o[0]-a[0],sy=o[1]-a[1],sz=o[2]-a[2],u=(sx*hx+sy*hy+sz*hz)*iv; if(u<0||u>1) continue; float qx=sy*e1[2]-sz*e1[1],qy=sz*e1[0]-sx*e1[2],qz=sx*e1[1]-sy*e1[0],v=(d[0]*qx+d[1]*qy+d[2]*qz)*iv; if(v<0||u+v>1) continue; float tt=(e2[0]*qx+e2[1]*qy+e2[2]*qz)*iv; if(tt>1e-3f&&tt<best){best=tt; if(tt<8) break;} }
   float lit=best>1e8f?1:(best-8)/14; if(lit<0)lit=0; if(best<1e8f&&lit>.8f)lit=.8f; L+=c*lit*B[k]; W+=c; }
  out[i]=L/(W>1e-6f?W:1e-6f);} }

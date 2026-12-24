// выборка поля расстояний по точкам с переносом: out = min(out, d(M·p))
void samp(const float*d,int nx,int ny,int nz,const float*lo,float h,const float*M,const float*P,int n,float*out){
  float ih=1.f/h; long sx=(long)ny*nz, sy=nz;
  for(int i=0;i<n;i++){ float x=P[i*3],y=P[i*3+1],z=P[i*3+2]; float q[3]; for(int k=0;k<3;k++) q[k]=(M[k*4]*x+M[k*4+1]*y+M[k*4+2]*z+M[k*4+3]-lo[k])*ih; float ex=0;
    int N[3]={nx,ny,nz}; int I[3]; float f[3]; for(int k=0;k<3;k++){ float m=N[k]-1.001f; if(q[k]<0){ex+=q[k]*q[k];q[k]=0;} else if(q[k]>m){ex+=(q[k]-m)*(q[k]-m);q[k]=m;} I[k]=(int)q[k]; f[k]=q[k]-I[k]; }
    const float*c=d+I[0]*sx+I[1]*sy+I[2]; float a=c[0]*(1-f[2])+c[1]*f[2],b=c[sy]*(1-f[2])+c[sy+1]*f[2],e=c[sx]*(1-f[2])+c[sx+1]*f[2],g=c[sx+sy]*(1-f[2])+c[sx+sy+1]*f[2]; float v=(a*(1-f[1])+b*f[1])*(1-f[0])+(e*(1-f[1])+g*f[1])*f[0]; if(ex>0) v+=h*__builtin_sqrtf(ex); if(v<out[i]) out[i]=v; } }

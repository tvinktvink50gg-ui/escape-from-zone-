// хват: пальцы закрываются до касания (каждая фаланга сама), ладонь прижата, запястье и локоть — как у живого человека
// gcc -O3 -march=native -ffast-math -shared -fPIC -o /tmp/grasp.so grasp.c -lm
#include <math.h>
#include <string.h>
#include <stdlib.h>
typedef float F; typedef struct {F m[12];} M; // 3×4 по строкам
static int N; static F *HP,*HN; static int *B0,*B1,*FI,*SG; static F *WG; static unsigned char *PALM,*PAD; static F J[24][3],AX[5][2][3],H0[3],PN[3],A0[3],V0[3],LU,LF; static int fs[6],*FL;
static F *cpf(const F*a,int n){F*r=malloc(n*4);memcpy(r,a,n*4);return r;} static int*cpi(const int*a,int n){int*r=malloc(n*4);memcpy(r,a,n*4);return r;}
static inline F dot(const F*a,const F*b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];} static inline void nrm(F*a){F l=1/sqrtf(dot(a,a)+1e-20f);a[0]*=l;a[1]*=l;a[2]*=l;} static inline void crs(const F*a,const F*b,F*o){o[0]=a[1]*b[2]-a[2]*b[1];o[1]=a[2]*b[0]-a[0]*b[2];o[2]=a[0]*b[1]-a[1]*b[0];}
static inline F cl(F v,F a,F b){return v<a?a:v>b?b:v;} static inline F sq(F x){return x*x;} static inline F ov(F x,F l){return x>l?x-l:x<-l?x+l:0;}
void init(int n,const F*p,const F*nr,const int*b0,const int*b1,const F*w,const int*fi,const int*sg,const unsigned char*palm,const unsigned char*pad,const F*j,const F*ax,const F*h0,const F*pn,const F*a0){
  N=n;HP=cpf(p,n*3);HN=cpf(nr,n*3);B0=cpi(b0,n);B1=cpi(b1,n);WG=cpf(w,n);FI=cpi(fi,n);SG=cpi(sg,n);PALM=malloc(n);memcpy(PALM,palm,n);PAD=malloc(n);memcpy(PAD,pad,n);memcpy(J,j,288);memcpy(AX,ax,120);memcpy(H0,h0,12);memcpy(PN,pn,12);memcpy(A0,a0,12);
  FL=malloc(n*4);int k=0;for(int f=-1;f<5;f++){fs[f+1]=k;for(int i=0;i<n;i++)if(FI[i]==f)FL[k++]=i;} /* порядок: ладонь, пальцы 0…4 */
  F d[3];for(int i=0;i<3;i++)d[i]=J[1][i]-J[0][i];LU=sqrtf(dot(d,d));for(int i=0;i<3;i++)V0[i]=J[3][i]-J[1][i];LF=sqrtf(dot(V0,V0));nrm(V0); }
static M mul(const M*a,const M*b){M r;for(int i=0;i<3;i++)for(int j=0;j<4;j++)r.m[i*4+j]=a->m[i*4]*b->m[j]+a->m[i*4+1]*b->m[4+j]+a->m[i*4+2]*b->m[8+j]+(j==3?a->m[i*4+3]:0);return r;}
static inline void ap(const M*a,const F*p,F*o){for(int i=0;i<3;i++)o[i]=a->m[i*4]*p[0]+a->m[i*4+1]*p[1]+a->m[i*4+2]*p[2]+a->m[i*4+3];}
static M about(const F*ax,F a,const F*o){M r;F c=cosf(a),s=sinf(a),t=1-c,x=ax[0],y=ax[1],z=ax[2];F R[9]={t*x*x+c,t*x*y-s*z,t*x*z+s*y,t*x*y+s*z,t*y*y+c,t*y*z-s*x,t*x*z-s*y,t*y*z+s*x,t*z*z+c};for(int i=0;i<3;i++){for(int j=0;j<3;j++)r.m[i*4+j]=R[i*3+j];r.m[i*4+3]=o[i]-R[i*3]*o[0]-R[i*3+1]*o[1]-R[i*3+2]*o[2];}return r;}
// ---- поле пушки
typedef struct {const F*d;int n[3];F lo[3],h;M inv;} Part; static Part PT[16]; static int NP; static int MI;
void field(int k,const F*d,int nx,int ny,int nz,const F*lo,F h,const F*inv){Part*p=PT+k;p->d=d;p->n[0]=nx;p->n[1]=ny;p->n[2]=nz;memcpy(p->lo,lo,12);p->h=h;memcpy(p->inv.m,inv,48);} void fieldn(int n,int mirror){NP=n;MI=mirror;}
static F sdf(const F*P){F q0[3]={MI?-P[0]:P[0],P[1],P[2]},best=9;for(int t=0;t<NP;t++){Part*p=PT+t;F q[3];ap(&p->inv,q0,q);F ih=1/p->h,ex=0,f[3];int I[3];for(int k=0;k<3;k++){q[k]=(q[k]-p->lo[k])*ih;F m=p->n[k]-1.001f;if(q[k]<0){ex+=q[k]*q[k];q[k]=0;}else if(q[k]>m){ex+=sq(q[k]-m);q[k]=m;}I[k]=(int)q[k];f[k]=q[k]-I[k];}
  long sx=(long)p->n[1]*p->n[2],sy=p->n[2];const F*c=p->d+I[0]*sx+I[1]*sy+I[2];F a=c[0]*(1-f[2])+c[1]*f[2],b=c[sy]*(1-f[2])+c[sy+1]*f[2],e=c[sx]*(1-f[2])+c[sx+1]*f[2],g=c[sx+sy]*(1-f[2])+c[sx+sy+1]*f[2];F v=(a*(1-f[1])+b*f[1])*(1-f[0])+(e*(1-f[1])+g*f[1])*f[0];if(ex>0)v+=p->h*sqrtf(ex);if(v<best)best=v;}return best;}
void sample(const F*P,int n,F*o){for(int i=0;i<n;i++)o[i]=sdf(P+i*3);}
// ---- палец
static void ffk(int i,const M*H,const F*a,M*o){M r=about(AX[i][1],a[1],J[4+i*3]),q=about(AX[i][0],a[0],J[4+i*3]);r=mul(&r,&q);o[0]=mul(H,&r);for(int j=1;j<3;j++){r=about(AX[i][0],a[j+1],J[4+i*3+j]);o[j]=mul(&o[j-1],&r);}}
static inline void pt(int v,const M*H,const M*fg,int i,F*o){F a[3],b[3];const M*x=B0[v]==3?H:&fg[B0[v]-4-i*3],*y=B1[v]==3?H:(B1[v]>=4+i*3&&B1[v]<7+i*3)?&fg[B1[v]-4-i*3]:H;ap(x,HP+v*3,a);if(WG[v]>.995f){memcpy(o,a,12);return;}ap(y,HP+v*3,b);F w=WG[v];for(int k=0;k<3;k++)o[k]=a[k]*w+b[k]*(1-w);}
static void mins(int i,const M*H,const F*a,F*m,F*pad){M g[3];ffk(i,H,a,g);m[0]=m[1]=m[2]=9;if(pad)pad[0]=pad[1]=pad[2]=9;for(int k=fs[i+1];k<(i<4?fs[i+2]:N);k++){int v=FL[k];F p[3];pt(v,H,g,i,p);F d=sdf(p);int s=SG[v];if(d<m[s])m[s]=d;if(pad&&PAD[v]&&d<pad[s])pad[s]=d;}}
static const F LO[3]={-.30f,-.28f,-.15f},HI[3]={1.40f,1.75f,1.05f},RT[3]={.055f,.070f,.040f};
/* закрыть палец i: a — углы (вбок уже задан), tol — допустимый вход; возвращает, сколько фаланг упёрлось */
static int shut(int i,const M*H,F*a,F tol,const F*maxa,F*pad){F m[3];int fr[3]={0,0,0},ct=0;static const int id[3]={0,2,3};
  mins(i,H,a,m,0); /* открыт и уже внутри — отвести в костяшке */ for(int k=0;k<8&&(m[0]<-tol||m[1]<-tol||m[2]<-tol)&&a[0]>LO[0];k++){a[0]-=.07f;mins(i,H,a,m,0);}
  for(int it=0;it<60;it++){if(fr[0]&&fr[1]&&fr[2])break;F s[4];memcpy(s,a,16);int mv=0;for(int j=0;j<3;j++)if(!fr[j]){F h=maxa?fminf(HI[j],maxa[j]):HI[j];if(a[id[j]]>=h)fr[j]=1;else{a[id[j]]=fminf(h,a[id[j]]+RT[j]);mv=1;}}if(!mv)break;mins(i,H,a,m,0);int hit=-1;for(int j=0;j<3;j++)if(m[j]<-tol)hit=j;
    if(hit>=0){ /* упёрлась фаланга hit: суставы до неё встают, дальние идут дальше */ int any=0;for(int j=0;j<=hit;j++)if(!fr[j]){a[id[j]]=s[id[j]];fr[j]=1;any=1;ct++;} if(!any){for(int j=0;j<3;j++)if(!fr[j]){a[id[j]]=s[id[j]];fr[j]=1;}} else {mins(i,H,a,m,0);for(int j=hit+1;j<3;j++)if(m[j]<-tol&&!fr[j]){a[id[j]]=s[id[j]];}}}}
  mins(i,H,a,m,pad);return ct;}
// ---- рука: запястье W, оси кисти RH (кисть ← покой), плечо S. Ищем направление предплечья: удобное запястье, локоть внизу, плечо почти на месте
static void hv(const F*R,const F*v,F*o){for(int i=0;i<3;i++)o[i]=R[i*3]*v[0]+R[i*3+1]*v[1]+R[i*3+2]*v[2];} static void hvt(const F*R,const F*v,F*o){for(int i=0;i<3;i++)o[i]=R[i]*v[0]+R[i+3]*v[1]+R[i+6]*v[2];}
static F ac(F x){return acosf(cl(x,-1,1));} static F as(F x){return asinf(cl(x,-1,1));}
/* w: [0] вес плеча, см свободно; [1] вес запястья; [2] вес скрутки; [3] вес высоты локтя */
F armcost(const F*W,const F*R,const F*S,const F*f,const F*w,F*info){F v[3];hvt(R,f,v);F ex=as(dot(v,PN))-as(dot(V0,PN)),dv=atan2f(dot(v,A0),dot(v,H0))-atan2f(dot(V0,A0),dot(V0,H0));if(dv>M_PI)dv-=2*M_PI;if(dv<-M_PI)dv+=2*M_PI;
  F E[3],u[3];for(int i=0;i<3;i++){E[i]=W[i]-LF*f[i];u[i]=S[i]-E[i];}F l=sqrtf(dot(u,u));F ds=l-LU;F k=dot(u,f);F b[3];for(int i=0;i<3;i++)b[i]=u[i]-f[i]*k;F bl=sqrtf(dot(b,b));F pn[3],a0[3];hv(R,PN,pn);hv(R,A0,a0);F th=1.57f;if(bl>1e-4f)th=atan2f(dot(a0,b)/bl,dot(pn,b)/bl);if(th<-1.57f)th+=2*M_PI;F dt=th-1.5f;
  F c=w[1]*(sq(ex/(ex>0?.62f:.55f))+sq(dv/(dv>0?.34f:.26f))+3*sq(ov(ex,.95f)/.2f)+3*sq(ov(dv,.5f)/.15f));F tw=fabsf(dt);c+=w[2]*sq(tw/1.0f)*sq(tw/1.0f)*bl/(bl+.04f);c+=sq(ov(ds,w[4])/w[0]);F el=E[1]-(S[1]-.16f);c+=w[3]*sq(el>0?el/.12f:el/.35f);F out=E[0]-S[0]-.05f;c+=w[3]*.5f*sq(out/.16f);
  if(info){memcpy(info,E,12);info[3]=ex;info[4]=dv;info[5]=th;info[6]=ds;info[7]=c;}return c;}
static F DIR[400][3];static int ND=0; static void dirs(){ND=300;for(int i=0;i<ND;i++){F z=1-2*(i+.5f)/ND,r=sqrtf(1-z*z),p=i*2.399963f;DIR[i][0]=r*cosf(p);DIR[i][1]=r*sinf(p);DIR[i][2]=z;}}
F arm(const F*W,const F*R,const F*S,const F*w,F*info){if(!ND)dirs();F n[3],best=1e9f,bf[3];hv(R,V0,n);for(int i=0;i<ND;i++)if(dot(DIR[i],n)>.2f){F c=armcost(W,R,S,DIR[i],w,0);if(c<best){best=c;memcpy(bf,DIR[i],12);}}
  F st=.12f;for(int it=0;it<40&&st>.002f;it++){F a[3]={fabsf(bf[0])<.8f,fabsf(bf[0])>=.8f,0},x[3],y[3];crs(bf,a,x);nrm(x);crs(bf,x,y);int ok=0;for(int k=0;k<8;k++){F q[3];F ca=cosf(k*.785398f)*st,sa=sinf(k*.785398f)*st;for(int i=0;i<3;i++)q[i]=bf[i]+x[i]*ca+y[i]*sa;nrm(q);F c=armcost(W,R,S,q,w,0);if(c<best){best=c;memcpy(bf,q,12);ok=1;break;}}if(!ok)st*=.5f;}
  if(info){armcost(W,R,S,bf,w,info);memcpy(info+8,bf,12);}return best;}
// ---- цена хвата
/* H — кисть 3×4; q — 20 углов (вход — раскрытая поза, выход — закрытая); wt: веса; V — глаза←мир 3×4 (для руки); S — плечо в глазах; aw — веса руки;
   wt[0] вход ладони, [1] прижатие ладони, [2] подушечки, [3] рука, [4] ровные пальцы, [5] допуск, [6] маска пальцев, [7] предплечье сквозь пушку, [8] сколько пальцы должны обхватить (рад), [9] вес обхвата, [10] указательный тоже */
F grasp(const F*Hm,F*q,const F*wt,const F*V,const F*S,const F*aw,F*det){M H;memcpy(H.m,Hm,48);F tol=wt[5];F pen=0,ppen=0;int np=0;F pc=0;int nc=0;static F pd[4096];
  for(int k=0;k<fs[1];k++){int v=FL[k];F p[3];ap(&H,HP+v*3,p);F d=sdf(p);F e=d+.0008f;if(e<0){pen+=e*e;if(-e>ppen)ppen=-e;}np++;if(PALM[v]&&nc<4096)pd[nc++]=cl(d,0,.025f);}
  pen=pen/np*1e6f; /* ближние 60 % ладони */ for(int i=1;i<nc;i++){F x=pd[i];int j=i-1;while(j>=0&&pd[j]>x){pd[j+1]=pd[j];j--;}pd[j+1]=x;}int m6=nc*6/10;for(int i=0;i<m6;i++)pc+=pd[i];pc=pc/m6*1000;
  F pads=0,fp=0,ev=0,wr=0;int mask=(int)wt[6];int nf=0;F prev=-9,prev2=0;for(int i=1;i<5;i++){F pad[3],m[3];if(mask>>i&1){shut(i,&H,q+i*4,tol,0,pad);for(int j=0;j<3;j++)pads+=cl(pad[j],0,.02f)*1000*(j==2?1.3f:.85f);nf++;mins(i,&H,q+i*4,m,0);for(int j=0;j<3;j++)if(m[j]<-tol)fp+=sq((-m[j]-tol)*1000);F sm=q[i*4]+q[i*4+2];if(prev>-8){ev+=sq((sm-prev)/.45f)+sq((q[i*4]-prev2)/.30f);}prev=sm;prev2=q[i*4];ev+=.10f*sq(q[i*4]<0?q[i*4]/.12f:0);if(wt[9]>0&&(i>1||wt[10]>0)&&sm<wt[8])wr+=sq((wt[8]-sm)/.5f);}}
  pads/=nf*3?nf*3:1;F c=wt[0]*(pen+fp*.25f)+wt[1]*pc+wt[2]*pads+wt[4]*ev+wt[9]*wr,ca=0,inf[12]={0},fo=0;
  if(wt[3]>0||wt[7]>0){M v;memcpy(v.m,V,48);M E=mul(&v,&H);F R[9]={E.m[0],E.m[1],E.m[2],E.m[4],E.m[5],E.m[6],E.m[8],E.m[9],E.m[10]},W[3];ap(&E,J[3],W);ca=arm(W,R,S,aw,inf);c+=wt[3]*ca;
    if(wt[7]>0){ /* рукав: ось предплечья от 5 см за запястьем */ F f[3];for(int i=0;i<3;i++)f[i]=v.m[i]*inf[8]+v.m[4+i]*inf[9]+v.m[8+i]*inf[10];F w0[3];ap(&H,J[3],w0);for(int k=0;k<5;k++){F t=.05f+.045f*k,p[3]={w0[0]-f[0]*t,w0[1]-f[1]*t,w0[2]-f[2]*t};F d=sdf(p)-(.036f+.004f*k);if(d<0)fo+=sq(d*100);}c+=wt[7]*fo;}}
  if(det){det[0]=pen;det[1]=ppen*1000;det[2]=pc;det[3]=pads;det[4]=fp;det[5]=ev;det[6]=ca;det[7]=fo;memcpy(det+8,inf,48);}return c;}
/* большой палец: подушечка к поверхности, tgt — желаемое место кончика (мир руки) */
F thumb(const F*Hm,F*a,F tol,const F*tgt,F wt_,F wr){M H;memcpy(H.m,Hm,48);static const F lo[4]={-.55f,-.95f,-.35f,-.30f},hi[4]={.95f,.75f,.95f,1.15f};F best=1e9f,ba[4];
  F st[4]={.35f,.35f,.35f,.35f};F cur[4];for(int s=0;s<5;s++){static const F s0[5][4]={{0,0,0,0},{.4f,-.5f,.3f,.3f},{-.3f,.3f,.2f,.2f},{.5f,.3f,.2f,.2f},{0,-.7f,.3f,.3f}};memcpy(cur,s0[s],16);F sp=.30f,cc=1e9f;
    for(int it=0;it<14;it++){int imp=0;for(int k=-1;k<8;k++){F t[4];memcpy(t,cur,16);if(k>=0){t[k/2]=cl(t[k/2]+(k&1?-sp:sp),lo[k/2],hi[k/2]);}M g[3];ffk(0,&H,t,g);F pn=0,pm=0;int nm=0;F tip[3]={0,0,0};int nt=0;for(int q=fs[1];q<fs[2];q++){int v=FL[q];F p[3];pt(v,&H,g,0,p);F d=sdf(p),e=d+tol;if(e<0)pn+=e*e*1e6f;if(PAD[v]&&SG[v]==2){pm+=cl(fabsf(d),0,.03f);nm++;for(int i=0;i<3;i++)tip[i]+=p[i];nt++;}}
        pm=pm/(nm?nm:1)*1000;for(int i=0;i<3;i++)tip[i]/=nt?nt:1;F c=pn*.05f+pm*.5f+wr*(sq(t[0]/.8f)+sq(t[1]/.8f)+sq((t[2]-.15f)/.7f)+sq((t[3]-.2f)/.7f));if(tgt)c+=wt_*sqrtf(sq(tip[0]-tgt[0])+sq(tip[1]-tgt[1])+sq(tip[2]-tgt[2]))*100;if(c<cc-1e-5f){cc=c;memcpy(cur,t,16);imp=1;}}if(!imp)sp*=.55f;}
    if(cc<best){best=cc;memcpy(ba,cur,16);}}memcpy(a,ba,16);return best;}
void skin(const F*Hm,const F*q,F*o){M H;memcpy(H.m,Hm,48);M g[5][3];for(int i=0;i<5;i++)ffk(i,&H,q+i*4,g[i]);for(int v=0;v<N;v++){if(FI[v]<0)ap(&H,HP+v*3,o+v*3);else pt(v,&H,g[FI[v]],FI[v],o+v*3);}}
void closef(const F*Hm,F*q,F tol,int mask,F*pad){M H;memcpy(H.m,Hm,48);for(int i=1;i<5;i++)if(mask>>i&1)shut(i,&H,q+i*4,tol,0,pad+i*3);}

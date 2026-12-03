#pragma once
#include <cmath>
#include <cstdint>
#include <cstddef>
#ifdef __CUDACC__
#define HD __host__ __device__ inline
#else
#define HD inline
#endif
struct V3 { double x,y,z; };
HD V3 add(V3 a,V3 b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
HD V3 sub(V3 a,V3 b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
HD V3 mul(V3 a,double s){return {a.x*s,a.y*s,a.z*s};}
HD double dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
HD V3 norm(V3 a){return mul(a,1.0/fmax(sqrt(dot(a,a)),1e-12));}
HD V3 read3(const double* p){return {p[0],p[1],p[2]};}
HD V3 mix3(const double* a,const double* b,const double* c,int i,double u,double v,double w){return add(add(mul(read3(a+i),u),mul(read3(b+i),v)),mul(read3(c+i),w));}
HD uint8_t channel(double x){return static_cast<uint8_t>(nearbyint(fmin(1.0,fmax(0.0,x))*255.0));}
// Each pixel belongs to a single worker. The stable triangle order resolves ties.
HD void pixel(int x,int y,int width,int mode,const double* tris,const double* flat,const int* ids,int begin,int end,uint8_t* rgb,V3 base={.16,.65,.87}){
    double best=INFINITY, u=0,v=0,w=0; int winner=-1;
    for(int k=begin;k<end;++k){
        int i=ids[k]; const double* a=tris+39ULL*i; const double* b=a+13; const double* c=b+13;
        double den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
        if(fabs(den)<1e-10) continue;
        double p=x+0.5,q=y+0.5;
        double l0=((b[1]-c[1])*(p-c[0])+(c[0]-b[0])*(q-c[1]))/den;
        double l1=((c[1]-a[1])*(p-c[0])+(a[0]-c[0])*(q-c[1]))/den;
        double l2=1-l0-l1;
        if(l0< -1e-9 || l1< -1e-9 || l2< -1e-9) continue;
        double z=l0*a[2]+l1*b[2]+l2*c[2];
        if(z<best){best=z;winner=i;u=l0;v=l1;w=l2;}
    }
    uint8_t* out=rgb+3ULL*(static_cast<std::size_t>(y)*width+x);
    if(winner<0){out[0]=18;out[1]=25;out[2]=36;return;}
    V3 color;
    const double* a=tris+39ULL*winner;const double* b=a+13;const double* c=b+13;
    if(mode==1) color=read3(flat+3ULL*winner);
    else{
        u/=a[3];v/=b[3];w/=c[3];double s=u+v+w;u/=s;v/=s;w/=s;
        if(mode==2) color=mix3(a,b,c,10,u,v,w);
        else{
            V3 p=mix3(a,b,c,4,u,v,w),n=norm(mix3(a,b,c,7,u,v,w));
            V3 l=norm(sub({2.5,3.,4.},p)),eye=norm(sub({0.,0.,3.6},p));
            double d=fmax(dot(n,l),0.),spec=0.;
            if(d>0.){
                if(mode==3) spec=pow(fmax(dot(sub(mul(n,2.*dot(n,l)),l),eye),0.),32.);
                else spec=pow(fmax(dot(n,norm(add(l,eye))),0.),128.);
            }
            color=add(mul(base,.17+.78*d),{.48*spec,.48*spec,.48*spec});
        }
    }
    out[0]=channel(color.x);out[1]=channel(color.y);out[2]=channel(color.z);
}
#undef HD

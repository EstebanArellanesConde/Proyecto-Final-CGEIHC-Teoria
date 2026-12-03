#include <cuda_runtime.h>
#include "pixel.hpp"
#include "api.hpp"
#include <algorithm>
__global__ void draw(int width,int height,int mode,int tile,int nx,const double* tris,const double* flat,const int* offsets,const int* ids,uint8_t* out){
    int x=blockIdx.x*tile+threadIdx.x,y=blockIdx.y*tile+threadIdx.y;
    if(x>=width || y>=height) return;
    int k=blockIdx.y*nx+blockIdx.x;
    pixel(x,y,width,mode,tris,flat,ids,offsets[k],offsets[k+1],out);
}
EXPORT int renderer_device_count(){int n=0;return cudaGetDeviceCount(&n)==cudaSuccess?n:0;}
// Synchronous baseline; keep buffers private to each call for thread safety.
EXPORT int render_pixels(int width,int height,int mode,int tile,int nx,int ny,int n,int count,const double* tris,const double* flat,const int* offsets,const int* ids,uint8_t* out){
    double *t=nullptr,*f=nullptr; int *o=nullptr,*i=nullptr;uint8_t* p=nullptr;
    cudaError_t e=cudaSuccess;
    std::size_t tb=39ULL*std::max(n,1)*sizeof(double),fb=3ULL*std::max(n,1)*sizeof(double),ob=(static_cast<std::size_t>(nx)*ny+1)*sizeof(int),ib=static_cast<std::size_t>(std::max(count,1))*sizeof(int),pb=3ULL*width*height;
    #define TRY(call) do{e=(call);if(e!=cudaSuccess)goto done;}while(0)
    TRY(cudaMalloc(&t,tb));TRY(cudaMalloc(&f,fb));TRY(cudaMalloc(&o,ob));TRY(cudaMalloc(&i,ib));TRY(cudaMalloc(&p,pb));
    if(n){TRY(cudaMemcpy(t,tris,39ULL*n*sizeof(double),cudaMemcpyHostToDevice));TRY(cudaMemcpy(f,flat,3ULL*n*sizeof(double),cudaMemcpyHostToDevice));}
    TRY(cudaMemcpy(o,offsets,ob,cudaMemcpyHostToDevice));
    if(count){TRY(cudaMemcpy(i,ids,static_cast<std::size_t>(count)*sizeof(int),cudaMemcpyHostToDevice));}
    draw<<<dim3(nx,ny),dim3(tile,tile)>>>(width,height,mode,tile,nx,t,f,o,i,p);
    TRY(cudaGetLastError());TRY(cudaMemcpy(out,p,pb,cudaMemcpyDeviceToHost));
    done: cudaFree(t);cudaFree(f);cudaFree(o);cudaFree(i);cudaFree(p);return static_cast<int>(e);
    #undef TRY
}

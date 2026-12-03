#include "pixel.hpp"
#include "api.hpp"
#include <algorithm>
#include <thread>
#include <vector>
#include <cstdlib>

static int draw_pixels(int width,int height,int mode,int tile,int nx,int ny,
    const double* tris,const double* flat,const int* offsets,const int* ids,uint8_t* out,V3 base){
    const int total=nx*ny;
    auto draw=[&](int k){
        int x0=(k%nx)*tile,y0=(k/nx)*tile;
        for(int y=y0;y<height && y<y0+tile;++y)
            for(int x=x0;x<width && x<x0+tile;++x)
                pixel(x,y,width,mode,tris,flat,ids,offsets[k],offsets[k+1],out,base);
    };
#ifdef _OPENMP
    #pragma omp parallel for schedule(static) if(total>=256)
    for(int k=0;k<total;++k) draw(k);
#else
    // Portable threaded fallback, including the standalone MSVC package.
    // No OpenMP runtime DLL is needed. Each worker owns separate tiles.
    unsigned workers=std::min(4u,std::max(1u,std::thread::hardware_concurrency()));
    if(const char* env=std::getenv("RENDERER_CPU_THREADS")){
        char* end=nullptr;long n=std::strtol(env,&end,10);
        if(end!=env && *end=='\0' && n>=1 && n<=64) workers=static_cast<unsigned>(n);
    }
    if(total<256) workers=1;
    workers=std::min(workers,static_cast<unsigned>(total));
    if(workers<=1){for(int k=0;k<total;++k) draw(k);return 0;}
    std::vector<std::thread> pool;
    try {
        pool.reserve(workers-1);
        for(unsigned j=1;j<workers;++j)
            pool.emplace_back([&,j]{for(int k=static_cast<int>(j);k<total;k+=workers)draw(k);});
        for(int k=0;k<total;k+=workers)draw(k);
    } catch (...) {
        for(auto& t:pool)if(t.joinable())t.join();
        // Complete the frame serially if a thread could not be started.
        for(int k=0;k<total;++k)draw(k);
        return 0;
    }
    for(auto& t:pool)t.join();
#endif
    return 0;
}
EXPORT int render_pixels_v2(int width,int height,int mode,int tile,int nx,int ny,int n,int count,
    const double* tris,const double* flat,const int* offsets,const int* ids,uint8_t* out,const double* base){
    (void)n;(void)count;
    return draw_pixels(width,height,mode,tile,nx,ny,tris,flat,offsets,ids,out,read3(base));
}
EXPORT int render_pixels(int width,int height,int mode,int tile,int nx,int ny,int n,int count,
    const double* tris,const double* flat,const int* offsets,const int* ids,uint8_t* out){
    const double base[]={.16,.65,.87};
    return render_pixels_v2(width,height,mode,tile,nx,ny,n,count,tris,flat,offsets,ids,out,base);
}

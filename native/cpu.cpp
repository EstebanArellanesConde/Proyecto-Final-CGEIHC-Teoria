#include "pixel.hpp"
#include "api.hpp"
EXPORT int render_pixels(int width,int height,int mode,int tile,int nx,int ny,int n,int count,const double* tris,const double* flat,const int* offsets,const int* ids,uint8_t* out){
    (void)n;(void)count;
    #ifdef _OPENMP
    #pragma omp parallel for schedule(static) if(nx*ny>=256)
    #endif
    for(int k=0;k<nx*ny;++k){
        int x0=(k%nx)*tile,y0=(k/nx)*tile;
        for(int y=y0;y<height && y<y0+tile;++y)
            for(int x=x0;x<width && x<x0+tile;++x)
                pixel(x,y,width,mode,tris,flat,ids,offsets[k],offsets[k+1],out);
    }
    return 0;
}

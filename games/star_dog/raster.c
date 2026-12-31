/* Convex polygon fans. Interpolate reciprocal camera depth in screen space. */
static void triangle(unsigned *pixels,int stride,int width,int height,float *depth,
                     unsigned color,const float *a,const float *b,const float *c){
    float bx=b[0]-a[0], by=b[1]-a[1], cx=c[0]-a[0], cy=c[1]-a[1];
    float det=bx*cy-by*cx;
    if(det>-0.00001f && det<0.00001f) return;
    int left=width,right=0,top=height,bottom=0;
    const float *verts[]={a,b,c};
    for(int i=0;i<3;i++){
        float x=verts[i][0],y=verts[i][1];
        int ix=x<0?0:x>=width?width-1:(int)x;
        int iy=y<0?0:y>=height?height-1:(int)y;
        if(ix<left)left=ix;
        if(ix>right)right=ix;
        if(iy<top)top=iy;
        if(iy>bottom)bottom=iy;
    }
    bx/=det; by/=det; cx/=det; cy/=det;
    for(int y=top;y<=bottom;y++){
        float dy=y+.5f-a[1];
        for(int x=left;x<=right;x++){
            float dx=x+.5f-a[0];
            float u=dx*cy-dy*cx,v=dy*bx-dx*by;
            if(u<-.000002f || v<-.000002f || u+v>1.000002f)continue;
            float z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]);
            int i=y*width+x;
            if(z>depth[i]){
                depth[i]=z;
                pixels[y*stride+x]=color;
            }
        }
    }
}

#ifdef _WIN32
__declspec(dllexport)
#endif
void raster(unsigned *pixels,int stride,int width,int height,float *depth,const float *p,int count){
    while(count>=4){
        int n=(int)p[0];
        if(n<3 || n>(count-4)/3)return;
        unsigned color=0xff000000u|((unsigned)p[1]<<16)|((unsigned)p[2]<<8)|(unsigned)p[3];
        p+=4;
        for(int j=2;j<n;j++)triangle(pixels,stride,width,height,depth,color,p,p+3*j-3,p+3*j);
        p+=3*n;
        count-=4+3*n;
    }
}

/* Star Dog's native drawing.  Models are lit, clipped and projected into a float buffer of
 * polygons (count, red, green, blue, then x, y, 1/depth for each corner); polygons are then filled
 * with a depth buffer, interpolating reciprocal camera depth in screen space. */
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
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

/* Fill the polygons that start at each of the given places in the buffer. */
EXPORT void paint_list(unsigned *pixels,int stride,int width,int height,float *depth,
                       const float *data,const int *starts,int count){
    for(int i=0;i<count;i++){
        const float *p=data+starts[i];
        int n=(int)p[0];
        unsigned color=0xff000000u|((unsigned)p[1]<<16)|((unsigned)p[2]<<8)|(unsigned)p[3];
        p+=4;
        for(int j=2;j<n;j++)triangle(pixels,stride,width,height,depth,color,p,p+3*j-3,p+3*j);
    }
}

#define CORNERS 64

static int blend(int a,int b,double k){
    if(k>1.0)k=1.0;
    if(k<0.0)k=0.0;
    return (int)(a+(b-a)*k);
}

/* One model.  src holds, for each face: corners, two-sided, normal, first corner, colour, corners.
 * v is the view, laid out as view.py packs it.  Returns how many polygons came out. */
EXPORT int build_model(const double *src,int faces,const double *v,float *out,
                       double *depths,int *starts,int base,int *used){
    const double *o=v,*m=v+3,*eye=v+12,*light=v+15;
    double scale=v[18],focal=v[19],half=v[20],left=v[21],right=v[22],haze=v[23];
    const double *fog=v+24,*tint=v+28;
    int tinted=v[27]!=0.0,made=0,at=0;
    double cam[CORNERS][3],cut[CORNERS*2][3];
    for(int f=0;f<faces;f++){
        int n=(int)src[0],two=src[1]!=0.0;
        double nx=src[2],ny=src[3],nz=src[4];
        const double *first=src+5,*colour=src+8,*pts=src+11;
        src=pts+3*n;
        if(nx*(first[0]*scale-eye[0])+ny*(first[1]*scale-eye[1])+nz*(first[2]*scale-eye[2])>=0){
            if(!two)continue;
            nx=-nx;ny=-ny;nz=-nz;
        }
        double lit=nx*light[0]+ny*light[1]+nz*light[2];
        lit=lit>0?.55+.55*lit:.55;
        int shade[3];
        for(int c=0;c<3;c++){
            shade[c]=(int)(colour[c]*lit);
            if(shade[c]>255)shade[c]=255;
            if(tinted)shade[c]=blend(shade[c],(int)tint[c],.75);
            if(haze>0)shade[c]=blend(shade[c],(int)fog[c],haze);
        }
        int behind=0,ahead=0;
        for(int i=0;i<n;i++){
            double px=pts[3*i],py=pts[3*i+1],pz=pts[3*i+2];
            cam[i][0]=o[0]+m[0]*px+m[3]*py+m[6]*pz;
            cam[i][1]=o[1]+m[1]*px+m[4]*py+m[7]*pz;
            cam[i][2]=o[2]+m[2]*px+m[5]*py+m[8]*pz;
            if(cam[i][2]<4)behind=1;
            if(cam[i][2]>4)ahead=1;
        }
        double (*shown)[3]=cam;
        int count=n;
        if(behind){
            /* Keep only what is in front of the near plane. */
            if(!ahead)continue;
            const double *a=cam[n-1];
            count=0;
            for(int i=0;i<n;i++){
                const double *b=cam[i];
                if((a[2]<4)!=(b[2]<4)){
                    double t=(4-a[2])/(b[2]-a[2]);
                    cut[count][0]=a[0]+(b[0]-a[0])*t;
                    cut[count][1]=a[1]+(b[1]-a[1])*t;
                    cut[count][2]=4;
                    count++;
                }
                if(!(b[2]<4)){
                    cut[count][0]=b[0];cut[count][1]=b[1];cut[count][2]=b[2];
                    count++;
                }
                a=b;
            }
            shown=cut;
        }
        if(count<3)continue;
        float *p=out+at+4;
        double sum=0;
        int west=1,east=1,above=1,below=1;
        for(int i=0;i<count;i++){
            double d=shown[i][2],k=focal/d;
            double x=240+shown[i][0]*k,y=half-shown[i][1]*k;
            *p++=(float)x;*p++=(float)y;*p++=(float)(1/d);
            sum+=d;
            if(x>=left)west=0;
            if(x<right)east=0;
            if(y>=0)above=0;
            if(y<half*2)below=0;
        }
        if(west||east||above||below)continue;
        out[at]=(float)count;
        out[at+1]=(float)shade[0];out[at+2]=(float)shade[1];out[at+3]=(float)shade[2];
        depths[made]=sum/count;
        starts[made]=base+at;
        made++;
        at+=4+3*count;
    }
    *used=at;
    return made;
}

"""Star Dog's 5x7 cabinet lettering, with a bright top edge and shaded baseline."""
from functools import lru_cache
import pygame as pg

# Five vertical columns per glyph, bit zero at the top.
CHARS="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
BITS="""7e0909097e 7f49494936 3e41414122 7f4141221c 7f49494941 7f09090901
3e41495172 7f0808087f 00417f4100 204040403f 7f08142241 7f40404040
7f020c027f 7f0408107f 3e4141413e 7f09090906 3e4151215e 7f09192946
2649494932 01017f0101 3f4040403f 1f2040201f 7f2018207f 6314081463
0304780403 6151494543 3e5149453e 00427f4000 6251494946 2241494936
1814127f10 2745454539 3e49494932 0161110907 3649494936 264949493e"""
GLYPHS=dict(zip(CHARS,map(bytes.fromhex,BITS.split())))
GLYPHS.update({k:bytes.fromhex(v) for k,v in {
" ":"0000","!":"5f","?":"0201510906",".":"6060",",":"8050","'":"03",":":"36",
"-":"08080808","+":"08083e0808","/":"6010080403","<":"08142241",">":"41221408",
"(":"1c2241",")":"41221c","%":"6313086463","=":"14141414","*":"14083e0814",
'"':"030003","_":"4040404040","[":"7f4141","]":"41417f"}.items()})


class Face:
    def __init__(self,n):
        self.n=n
        self.w,self.h={16:(6,7),18:(7,9),22:(9,12),28:(12,14),40:(15,23),64:(24,37),76:(36,46)}[n]

    def get_linesize(self):
        return self.h+4

    def size(self,text):
        width=sum(len(GLYPHS.get(ch,GLYPHS["?"]))+1 for ch in text.upper())
        return max(1,round(width*self.w/6)),self.h

    def render(self,text,antialias,color):
        return self.paint(text.upper(),tuple(color))

    @lru_cache(maxsize=512)
    def paint(self,text,color):
        raw=pg.Surface((max(1,sum(len(GLYPHS.get(c,GLYPHS["?"]))+1 for c in text)),7),pg.SRCALPHA)
        x=0
        for ch in text:
            for bits in GLYPHS.get(ch,GLYPHS["?"]):
                for y in range(7):
                    if bits & (1<<y):
                        raw.set_at((x,y),color)
                x+=1
            x+=1
        img=pg.transform.scale(raw,self.size(text))
        if self.n>=22 and max(color)>80:
            img.fill((42,42,42),(0,0,img.get_width(),self.h//6),special_flags=pg.BLEND_RGB_ADD)
            img.fill((202,202,222),(0,self.h*3//4,img.get_width(),self.h),special_flags=pg.BLEND_RGB_MULT)
        return img

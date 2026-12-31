"""Low-poly free-flight surfaces. Tiles are fixed in world space."""
from functools import lru_cache
import math
import pygame as pg
from view import mix, split_depth

# Elevation, distant haze, shadow, midtone, sunlit face, detail.
PALETTE={
    7:(0,(46,24,71),(37,19,60),(54,29,84),(71,43,107),(136,76,163)),
    8:(-62,(180,212,243),(144,177,220),(181,208,237),(215,231,249),(229,241,255)),
    9:(0,(25,24,70),(19,17,46),(45,36,90),(63,51,115),(65,200,235)),
    10:(-84,(12,14,34),(21,23,43),(47,50,77),(74,77,101),(237,155,73)),
    11:(0,(48,101,145),(18,60,95),(26,85,125),(39,112,145),(135,207,220)),
    12:(0,(235,151,67),(190,91,44),(223,125,57),(245,165,78),(255,201,111)),
}
STEP=72


@lru_cache(4096)
def tile(stage,i,j):
    _,_,dark,mid,lit,accent=PALETTE[stage]
    seed=(i*353+j*719+i*j*31)%101
    faces=[]
    if stage in (8,11,12):
        # Adjacent cells share their four corners, including height.
        def corner(a,b):
            noise=((a*71+b*113+a*b*37)%83)/83
            rise={8:18,11:3,12:5}[stage]
            return ((a-i)*STEP+(noise-.5)*20,noise*rise,(b-j)*STEP)
        a,b,c,d=corner(i,j),corner(i+1,j),corner(i+1,j+1),corner(i,j+1)
        if stage!=8:
            # Shallow wave fronts and long wind-swept dune crests.
            def crest(k):
                h=(k*31+j*43)%17
                return ((k-i)*STEP,4+h*.08 if stage==11 else 6+h*.3,20+h*2)
            left,right=crest(i),crest(i+1)
            faces.extend([(mid,(a,b,right)),(dark,(right,left,a)),
                          (lit,(left,right,c)),(mid,(left,c,d))])
            for k in range(3 if stage==11 else 1):
                f=.14+k*.28
                span=.13 if stage==11 else .68
                def edge(q):
                    return tuple(u+q*(v-u) for u,v in zip(left,right))
                tip=edge(f+.04)
                faces.append((accent,(edge(f),edge(f+span),(tip[0],tip[1],tip[2]+2))))
            return faces
        ridge=(19+seed%31,23*(.6+seed/185),20+seed%33)
        faces.extend([(dark,(a,b,ridge)),(mid,(b,c,ridge)),
                      (lit,(c,d,ridge)),(mid if seed%2 else lit,(d,a,ridge))])
        if seed%3:
            def toward(target,f):
                return tuple(x+(y-x)*f for x,y in zip(ridge,target))
            faces.append((accent,(ridge,toward(c,.48),toward(d,.09))))
        return faces

    def panel(tone,x,z,x1,z1):
        faces.append((tone,((x,0,z),(x1,0,z),(x1,0,z1),(x,0,z1))))
    panel(dark,0,0,72,72)
    if stage==7:
        panel(mid if (i+j)%2 else lit,1,1,71,71)
        faces.append((accent,((36,0,28),(40,0,36),(36,0,44),(32,0,36))))
    elif stage==9:
        panel(mid,9,9,63,63)
        panel(lit,11,11,61,14)
        panel(accent if seed%2 else (207,71,158),10,12,11,53)
        for z in (8,32,56):
            panel((172,137,95),0,z,1,z+10)
        panel(lit,21,29,53,51)
        panel(dark,23,31,51,49)
    else:
        panel(mid,1,1,71,71)
        panel(lit,2,2,70,4)
        panel(dark,7,12,39,60)
        for x in range(10,38,6):
            panel(mid,x,15,x+3,57)
        panel(accent if seed%2 else (80,188,210),60,7,63,25)
    return faces


def draw(s,c,stage,reactor=False):
    y,haze,*_=PALETTE[stage]
    if reactor:y=-30
    horizon=round(c.h/2+c.focal*c.sp/c.cp)
    if horizon>=c.h or c.y<=y:return
    s.fill(haze,(0,max(0,horizon),480,c.h))
    # Cull tiles before projecting any of their faces. Transform their vertices
    # with the same camera as the structures, once per shared vertex.
    tiles=[]
    cx,cz=(int(c.x//STEP),int(c.z//STEP))
    extent=11
    for i in range(cx-extent,cx+extent):
        for j in range(cz-extent,cz+extent):
            x,z=i*STEP,j*STEP
            u,v,d=c.local(x+36,y,z+36)
            if d<-65 or abs(u)>max(0,d)*240/c.focal+120 or abs(v)>max(0,d)*c.h/(2*c.focal)+85:
                continue
            dist=math.hypot(x+36-c.x,z+36-c.z)
            if dist<730:tiles.append((dist,i,j))
    for dist,i,j in sorted(tiles,reverse=True):
        fog=max(0,(dist-225)/505)
        cache={}
        for index,(tone,face) in enumerate(tile(stage,i,j)):
            if dist>360 and index>=4:break
            points=[]
            for key in face:
                if key not in cache:
                    u,v,w=key
                    cache[key]=c.local(i*STEP+u,y+v,j*STEP+w)
                points.append(cache[key])
            if any(p[2]<3 for p in points):
                points=split_depth(points,3)[1]
                if len(points)<3:continue
            polygon=[(round(240+u*c.focal/d),round(c.h/2-v*c.focal/d)) for u,v,d in points]
            pg.draw.polygon(s,mix(tone,haze,fog) if fog else tone,polygon)

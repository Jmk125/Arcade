"""Faceted stone and mineral-lined tunnels for the Crumb Belt."""
import math
import random
from functools import lru_cache
import crumb,dream_mesh
from view import FAR
from view import draw_model as draw,flat,gem,mix
from flight_art import GOLD,ICE


@lru_cache(96)
def body(rx,ry,rz,seed):
    rng=random.Random(seed)
    mesh=[]
    bore=not rx
    # The tunnel is open at both ends, with an actual inside wall.
    profile=((1,22),(.65,17),(-.65,17),(-1,22),(-1.55,45),(-.6,86),
             (.1,226),(1,83),(1.6,46),(1,22)) if bore else (
             (-1,0),(-.78,.64),(-.32,.95),(.26,.97),(.78,.63),(1,0))
    n=16 if bore else 10
    prev=None
    for k,(depth,r) in enumerate(profile):
        ring=[]
        for j in range(n):
            angle=math.tau*(j+.24*(k%2))/n
            scale=r*(1 if bore and r<=22 else rng.uniform(.91,1.1))
            ring.append((math.cos(angle)*scale*(rx or 1),math.sin(angle)*scale*(ry or 1),depth*rz))
        if k==0:first=ring
        if bore and k==len(profile)-1:ring=first
        if prev:
            for j in range(n):
                a,b,c,d=prev[j-1],prev[j],ring[j],ring[j-1]
                col=mix((69,53,91),(222,168,132),rng.uniform(.18,.92))
                if not bore:
                    col=mix(col,((70,89,141),(175,96,63),(80,54,110))[seed%3],.31)
                if bore and k<=3:col=(69,61,97) if k==2 else (91,189,205)
                if profile[k-1][1]:mesh+=flat([a,b,c],col)
                if r:mesh+=flat([a,c,d],mix(col,(57,41,73),.22))
        prev=ring
    return mesh


def draw_field(s,c,w):
    if not crumb.START-650<w.z<crumb.END+60:return
    # The outer belt continues past all four edges of the flight envelope.
    # Stagger the layers so the ceiling and floor have parallax.
    for z in range(int(c.z//64)*64,int(c.z)+FAR,64):
        if not crumb.START-180<z<crumb.END:continue
        for sign in (-1,1):
            for j in range(5):
                seed=(z//64+sign*13+j*3)%12
                x=(j-2)*72+23*math.sin(z+j)
                y=30+sign*(109+9*math.cos(z*2+j))
                draw(s,c,dream_mesh.rock(seed),x,y,z+j*3,yaw=seed,roll=seed*.7,scale=35+seed%6)
            for j in range(3):
                draw(s,c,dream_mesh.rock((z+j)%12),sign*(148+9*math.sin(z+j)),j*57-28,
                     z-j*8,yaw=j+z,roll=j*.8,scale=32)
    for row in crumb.ROWS:
        z,kind,x,y,i=row
        if not -28<z-w.z<FAR:continue
        if kind=="bore":
            draw(s,c,body(0,0,21,i%6),x,y,z,roll=.08*w.time)
            for j in range(8):
                a=j*math.pi/4+.08*w.time
                draw(s,c,gem(0,0,0,1.2,1.2,2,ICE),x+22*math.cos(a),y+22*math.sin(a),z-22)
        else:
            for j,(u,v,d,rx,ry,rz) in enumerate(crumb.rocks(row,crumb.elapsed(w,row))):
                seed=(i+j)%7
                draw(s,c,body(rx,ry,rz,seed),u,v,d,roll=.07*math.sin(w.time+seed))
                if kind=="sweep":
                    for k in (-1,0,1):
                        draw(s,c,gem(0,0,0,1.4,2,2,GOLD),u+28*(1 if i%2 else -1),v+k*8,d-15)
        for j in range(6):
            x=(-1)**j*(124+7*math.sin(i+j))
            draw(s,c,dream_mesh.rock((i+j)%12),x,(i*43+j*23)%97-17,z+j*18-54,
                 yaw=w.time*.5+j,roll=w.time*.2,scale=4+j)


def hud(app):
    w=app.world
    if not crumb.START-220<w.z<crumb.END:return
    row=next((r for r in crumb.ROWS if r[0]>w.z),None)
    if row and row[1]=="sweep":
        app.text("CROSSING  "+(">>" if row[4]%2 else "<<")+"  BRAKE OR BOOST",16,GOLD,(240,61))
    elif row and row[1]=="bore":
        app.text("THREAD THE GAP",16,ICE,(240,61))

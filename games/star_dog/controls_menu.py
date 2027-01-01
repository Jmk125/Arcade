"""In-game button setup: each player picks their own buttons and stick direction."""
import pygame

D=pygame.draw
# Buttons a player can assign, by the names SDL gives a gamepad and the numbers a plain joystick uses.
NAMED={"a":"A","b":"B","x":"X","y":"Y","lb":"LEFTSHOULDER","rb":"RIGHTSHOULDER","back":"BACK","start":"START"}
RAW={"a":0,"b":1,"x":2,"y":3,"lb":4,"rb":5,"back":6,"start":7,"extra 1":8,"extra 2":10}
TRIGGERS=("lt","rt")
DEFAULTS={"fire":"a","bomb":"b","boost":"x","brake":"y","rollL":"lb","rollR":"rb","start":"start"}
ACTIONS=(("fire","FIRE"),("bomb","BOMB"),("boost","BOOST"),("brake","BRAKE"),
         ("rollL","ROLL LEFT"),("rollR","ROLL RIGHT"),("start","PAUSE"))
ROWS=[key for key,_ in ACTIONS]+["stick","defaults","done"]
WAIT=6.0


def down(stick,named):
    """Every assignable button held on one controller."""
    if named:
        held={key for key,name in NAMED.items()
              if named.get_button(getattr(pygame,"CONTROLLER_BUTTON_"+name))}
        # SDL maps each analog trigger to 0..32767. Ignore resting noise.
        for key,axis in zip(TRIGGERS,(pygame.CONTROLLER_AXIS_TRIGGERLEFT,pygame.CONTROLLER_AXIS_TRIGGERRIGHT)):
            if named.get_axis(axis)>=8192:held.add(key)
        return held
    return {key for key,n in RAW.items() if n<stick.get_numbuttons() and stick.get_button(n)}


def apply(binds,held,now):
    for action,button in binds.items():
        now[action]|=button in held
    # The triggers brake too, unless a player has given them another job.
    if not set(TRIGGERS)&set(binds.values()):
        now["brake"]|=bool(set(TRIGGERS)&held)


def bindings(data,seat):
    saved=data.get("buttons",{}).get(str(seat+1),{})
    return {key:saved.get(key,button) for key,button in DEFAULTS.items()}


def flipped(data,seat):
    return data.get("flip2",data.get("flip",False)) if seat else data.get("flip",False)


def flip(data,seat):
    # Write both, so changing one player never moves the other.
    both=[flipped(data,0),flipped(data,1)]
    both[seat]=not both[seat]
    data["flip"],data["flip2"]=both


def assign(data,seat,action,button):
    """Give an action a button.  Whatever had that button takes the old one."""
    binds=bindings(data,seat)
    old=binds[action]
    for other in binds:
        if binds[other]==button:binds[other]=old
    binds[action]=button
    data.setdefault("buttons",{})[str(seat+1)]=binds


class Screen:
    def __init__(self,back):
        self.back=back
        self.row=[0,0]
        self.waiting=[None,None]      # [action, seconds left, ready] while a button is being asked for

    def pads(self,app):
        return app.controls,app.partner

    def update(self,app,dt):
        for seat,pad in enumerate(self.pads(app)):
            if self.waiting[seat]:
                self.listen(app,seat,pad,dt)
                continue
            hit=pad.pressed
            move=hit["down"]-hit["up"]
            if move:
                self.row[seat]=(self.row[seat]+move)%len(ROWS)
                app.audio.play("menu")
            row=ROWS[self.row[seat]]
            if hit["bomb"] or (hit["fire"] and row=="done"):
                return self.leave(app)
            if row=="stick" and (hit["fire"] or hit["left"] or hit["right"]):
                flip(app.save_data,seat)
                app.save()
                app.audio.play("menu")
            elif hit["fire"] and row=="defaults":
                app.save_data.get("buttons",{}).pop(str(seat+1),None)
                app.save()
                app.audio.play("ring")
            elif hit["fire"] and pad.pads_for(seat):
                self.waiting[seat]=[row,WAIT,False]
                app.audio.play("menu")

    def listen(self,app,seat,pad,dt):
        action,left,ready=self.waiting[seat]
        held=set()
        for stick,named in pad.pads_for(seat):
            try:held|=down(stick,named)
            except pygame.error:pass
        left-=dt
        # Moving the stick, or waiting too long, keeps the old button.
        if left<=0 or any(pad.held[k] for k in ("left","right","up","down")):
            self.waiting[seat]=None
        elif not ready:
            self.waiting[seat]=[action,left,not held]      # first let go of the button that chose this row
        elif held:
            assign(app.save_data,seat,action,sorted(held)[0])
            app.save()
            app.audio.play("ring")
            self.waiting[seat]=None
            pad.block=True
        else:
            self.waiting[seat]=[action,left,True]

    def leave(self,app):
        app.audio.play("menu")
        app.go(self.back)

    def draw(self,app):
        s=app.screen
        app.panel((0,0,480,270),225)
        app.text("CONTROLS",28,(255,214,60),(240,18))
        for seat,pad in enumerate(self.pads(app)):
            x=10+seat*235
            mid=x+112
            app.panel((x,32,225,218),200)
            app.text("PLAYER %d"%(seat+1),18,(110,210,255),(mid,44))
            if not pad.pads_for(seat):
                app.text("NO CONTROLLER (KEYBOARD)",16,(170,174,196),(mid,58))
            binds=bindings(app.save_data,seat)
            for n,row in enumerate(ROWS):
                y=72+n*18
                picked=n==self.row[seat]
                if picked:D.rect(s,(37,77,124),(x+5,y-8,215,17))
                colour=(255,214,60) if picked else (244,244,250)
                if row=="defaults":
                    app.text("RESET BUTTONS",16,colour,(mid,y))
                    continue
                if row=="done":
                    app.text("DONE",16,colour,(mid,y))
                    continue
                if row=="stick":
                    name,value="STICK UP","DIVE" if flipped(app.save_data,seat) else "CLIMB"
                else:
                    name=dict(ACTIONS)[row]
                    value=binds[row].upper()
                    if row=="brake" and not set(TRIGGERS)&set(binds.values()):value+=" / LT / RT"
                    if self.waiting[seat] and self.waiting[seat][0]==row:value="PRESS A BUTTON"
                app.text(name,16,colour,(x+12,y),"midleft")
                app.text(value,16,colour,(x+213,y),"midright")
        app.text("A: CHANGE    B: BACK    WHILE ASKING, PUSH THE STICK TO CANCEL",16,(170,174,196),(240,261))

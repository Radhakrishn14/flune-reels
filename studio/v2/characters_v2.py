"""FLUNE DEALS permanent characters. All looks live here so they never change between Reels."""
import cairo, math
PI=math.pi
def rgb(h,a=1): h=h.lstrip('#'); return (int(h[0:2],16)/255,int(h[2:4],16)/255,int(h[4:6],16)/255,a)
BRAND=dict(navy="#0b1533",orange="#ff8a1f",yellow="#ffc933",red="#d93a2b",ice="#8fd8ff",white="#ffffff")
LINE="#2a1620"
CAST={
 "bunny":dict(name="BUNNY",role="The Student",skin="#e2a173",shade="#c47f57",hair="#241410",hi="#5a3426",top="#ff8a1f",top2="#d96a0c",pants="#33528f",shoe="#f4f4f8",accent="#ffc933"),
 "teja":dict(name="TEJA",role="The Tech Expert Friend",skin="#c98a5e",shade="#a96b45",hair="#120d12",hi="#3b3550",top="#138f9e",top2="#0b6b79",pants="#232a3d",shoe="#ff5a3c",accent="#8fd8ff"),
}
def fill(c,col,line=True,w=7):
    c.set_source_rgba(*rgb(col))
    if line: c.fill_preserve(); c.set_source_rgba(*rgb(LINE)); c.set_line_width(w); c.stroke()
    else: c.fill()
def ell(c,x,y,rx,ry,col,line=True,a=None,w=7):
    c.save(); c.translate(x,y); c.scale(rx,ry); c.new_sub_path(); c.arc(0,0,1,0,2*PI); c.restore()
    if a is None: fill(c,col,line,w)
    else: c.set_source_rgba(*rgb(col,a)); c.fill()
def rr(c,x,y,w,h,r):
    c.new_sub_path()
    for cx,cy,a in ((x+w-r,y+r,-PI/2),(x+w-r,y+h-r,0),(x+r,y+h-r,PI/2),(x+r,y+r,PI)): c.arc(cx,cy,r,a,a+PI/2)
    c.close_path()
def limb(c,pts,width,col):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for w,k in ((width+13,LINE),(width,col)):
        c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.set_line_width(w); c.set_source_rgba(*rgb(k)); c.stroke()
def path(c,pts):
    c.move_to(*pts[0])
    for p in pts[1:]:
        if len(p)==6: c.curve_to(*p)
        else: c.line_to(*p)
    c.close_path()
def arm_points(side,up,bend):
    sx,sy=side*112,-555
    ex=sx+side*math.sin(up)*150; ey=sy+math.cos(up)*150
    hx=ex+side*math.sin(up+bend)*140; hy=ey+math.cos(up+bend)*140
    return (sx,sy),(ex,ey),(hx,hy)
def arm(c,k,side,up,bend,point=False):
    s,e,h=arm_points(side,up,bend)
    limb(c,[s,e,h],60,k["top2"]); limb(c,[s,((s[0]+e[0])/2,(s[1]+e[1])/2)],66,k["top"])
    ell(c,h[0],h[1],36,36,k["skin"])
    if point:
        a=up+bend
        limb(c,[h,(h[0]+side*math.sin(a)*66,h[1]+math.cos(a)*66)],18,k["skin"])
def legs(c,k,walk,sit):
    for side in (-1,1):
        sw=math.sin(walk)*side if walk is not None else 0
        hip=(side*55,-335); foot=(side*68+sw*70,-30-max(0,sw)*45); knee=((hip[0]+foot[0])/2+sw*18,-180)
        limb(c,[hip,knee,foot],74,k["pants"]); ell(c,foot[0]+side*14,foot[1]+12,66,33,k["shoe"])
def torso(c,who,k):
    path(c,[(-128,-575),(-60,-610,60,-610,128,-575),(150,-470,128,-380,118,-318),(40,-298,-40,-298,-118,-318),(-128,-380,-150,-470,-128,-575)]); fill(c,k["top"])
    path(c,[(60,-590),(132,-560,142,-430,118,-322),(95,-314,80,-312,60,-308),(95,-400,100,-500,60,-590)]); fill(c,k["top2"],False)
    if who=="bunny":
        path(c,[(-70,-600),(-40,-540,40,-540,70,-600),(30,-618,-30,-618,-70,-600)]); fill(c,k["top2"])
        for s in (-1,1): limb(c,[(s*28,-560),(s*34,-470)],8,"#fff3d6"); limb(c,[(s*100,-575),(s*96,-400)],22,"#7a2e1d")
        rr(c,-68,-420,136,72,24); fill(c,k["top2"])
    else:
        path(c,[(-48,-606),(0,-520),(48,-606)]); fill(c,"#f4f7ff")
        limb(c,[(0,-520),(0,-315)],7,k["accent"])
        c.set_line_width(20); c.set_source_rgba(*rgb("#1b1b26")); c.arc(0,-612,78,.18*PI,.82*PI); c.stroke()
        for s in (-1,1): ell(c,s*76,-580,28,40,"#1b1b26"); ell(c,s*76,-580,11,18,k["accent"],False)
def eye(c,x,y,open_,look,mood):
    if open_<.18:
        c.set_line_width(10); c.set_source_rgba(*rgb(LINE)); c.arc(x,y-16,34,.2*PI,.8*PI); c.stroke(); return
    big=1.18 if mood=="shock" else 1
    c.save(); c.translate(x,y); c.scale(40*big,47*big*open_); c.arc(0,0,1,0,2*PI); c.restore(); fill(c,"#ffffff",True,6)
    ir=15 if mood=="shock" else 24
    ell(c,x+look[0]*12,y+look[1]*10+3,ir,ir*min(1,open_+.1),"#4a2413",False)
    ell(c,x+look[0]*12,y+look[1]*10+3,ir*.55,ir*.55*min(1,open_+.1),"#0d0505",False)
    ell(c,x+look[0]*12+8,y+look[1]*10-7,8,8,"#ffffff",False)
def mouth(c,y,o,mood):
    smile=mood in("happy","proud","neutral","wink")
    if mood=="shock" and o<.2: o=.75
    if o<.12:
        c.set_line_width(10); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*rgb(LINE))
        if smile: c.move_to(-42,y-8); c.curve_to(-18,y+22,18,y+22,42,y-8)
        elif mood=="sleep": c.arc(0,y+4,14,0,2*PI)
        else: c.move_to(-34,y+14); c.curve_to(-14,y-10,14,y-10,34,y+14)
        c.stroke(); return
    w=30+22*(1-abs(o-.5)); h=14+52*o
    if mood=="shock": w,h=34,62
    def shape():
        if smile or mood=="talk": path(c,[(-w-8,y-10),(-w/2,y-2,w/2,y-2,w+8,y-10),(w,y+h,-w,y+h,-w-8,y-10)])
        else: c.save(); c.translate(0,y+h*.35); c.scale(w,h*.65); c.new_sub_path(); c.arc(0,0,1,0,2*PI); c.restore()
    shape(); fill(c,"#5b1420")
    c.save(); shape(); c.clip()
    ell(c,0,y+h*.9,w*.75,h*.4,"#e8687a",False); c.rectangle(-w,y-14,2*w,19); fill(c,"#ffffff",False); c.restore()
def mouth_v(c,y,shape,o,mood):
    if shape=="closed" or o<.08: return mouth(c,y,0,mood)
    if shape=="mid": return mouth(c,y,o,mood)
    if shape=="oo": w,h=18+12*o,24+34*o
    elif shape=="ee": w,h=50+12*o,12+16*o
    else: w,h=34+14*o,26+64*o
    def sh():
        if shape=="oo": c.save(); c.translate(0,y+h*.45); c.scale(w,h*.6); c.new_sub_path(); c.arc(0,0,1,0,2*PI); c.restore()
        else: path(c,[(-w-6,y-8),(-w/2,y-1,w/2,y-1,w+6,y-8),(w,y+h,-w,y+h,-w-6,y-8)])
    sh(); fill(c,"#5b1420")
    c.save(); sh(); c.clip()
    ell(c,0,y+h*.9,w*.75,h*.4,"#e8687a",False)
    if shape!="oo": c.rectangle(-w,y-12,2*w,16); fill(c,"#ffffff",False)
    c.restore()
def head(c,who,k,mood,m,blink,look,t,viseme=None):
    # back hair
    if who=="bunny": ell(c,0,-790,188,180,k["hair"])
    else: ell(c,0,-800,170,162,k["hair"])
    for s in (-1,1): ell(c,s*166,-745,34,46,k["skin"]); ell(c,s*168,-745,14,24,k["shade"],False)
    face=[(-165,-800),(-170,-690,-120,-590,0,-578),(120,-590,170,-690,165,-800),(160,-960,-160,-960,-165,-800)]
    path(c,face); fill(c,k["skin"])
    c.save(); path(c,face); c.clip(); ell(c,150,-700,90,170,k["shade"],True if False else False,.55); ell(c,-60,-860,80,55,"#ffffff",False,.14); c.restore()
    if mood in("happy","proud","wink","shock"):
        for s in (-1,1): ell(c,s*112,-688,30,17,"#ff6b5e",False,.38)
    o=1-blink
    if mood=="sleep": o=0
    if mood=="panic": o=min(o,1)
    for s in (-1,1):
        oo=0 if (mood=="wink" and s==1) else o
        eye(c,s*68,-748,oo,look,mood)
    # brows: inner end up = worried
    inner={"panic":-30,"sad":-24,"shock":-10,"proud":6,"curious":-12 ,"sleep":0}.get(mood,0); lift=-22 if mood=="shock" else 0
    for s in (-1,1):
        extra=-20 if (mood=="curious" and s==1) else 0
        limb(c,[(s*26,-822+inner+lift+extra),(s*108,-826+lift+extra)],13,k["hair"])
    path(c,[(-6,-722),(16,-690,20,-678,-8,-672)]); c.set_source_rgba(*rgb(k["shade"])); c.set_line_width(9); c.stroke()
    (mouth_v(c,-645,viseme,m,mood) if viseme else mouth(c,-645,m,mood))
    if who=="bunny":
        path(c,[(-182,-790),(-215,-960,-80,-1010,-20,-965),(-10,-1040,60,-1050,66,-985),(100,-1025,160,-990,142,-948),(210,-925,200,-840,178,-785),(160,-860,120,-880,100,-890),(90,-850,60,-838,36,-832),(52,-866,50,-886,44,-902),(-20,-850,-90,-840,-112,-834),(-100,-866,-100,-880,-96,-892),(-135,-870,-165,-840,-182,-790)]); fill(c,k["hair"])
        limb(c,[(-70,-945),(-10,-968)],12,k["hi"]); limb(c,[(48,-978),(100,-962)],10,k["hi"])
    else:
        path(c,[(-172,-780),(-190,-900,-130,-985,-20,-985),(40,-1055,200,-1020,186,-905),(184,-860,176,-820,166,-790),(155,-865,128,-895,96,-908),(20,-860,-70,-870,-130,-890),(-150,-860,-165,-825,-172,-780)]); fill(c,k["hair"])
        limb(c,[(-20,-958),(70,-990),(140,-962)],12,k["hi"])
        for s in (-1,1):
            rr(c,s*68-56,-796,112,94,30); c.set_source_rgba(*rgb(k["accent"],.13)); c.fill_preserve(); c.set_source_rgba(*rgb("#10131f")); c.set_line_width(11); c.stroke()
            limb(c,[(s*124,-762),(s*160,-756)],9,"#10131f")
        limb(c,[(-12,-762),(12,-762)],9,"#10131f")
    if mood=="panic":
        q=(t*.9)%1
        for s,yy in ((1,-870),(-1,-850)):
            x=s*196; y=yy+q*70
            path(c,[(x,y-30),(x+20,y,x+22,y+24,x,y+24),(x-22,y+24,x-20,y,x,y-30)]); fill(c,"#8fd8ff")
def draw(c,who,x,y,scale=1,t=0,mood="neutral",mouth_open=0,arms=((.18,.1),(.18,.1)),point=None,look=(0,0),tilt=0,walk=None,flip=False,shadow=True,viseme=None):
    k=CAST[who]; c.save(); c.translate(x,y); c.scale(scale*(-1 if flip else 1),scale)
    if shadow: ell(c,0,8,190,36,"#000000",False,.28)
    breathe=math.sin(t*2.6+(0 if who=="bunny" else 1.7))*5
    bob=-abs(math.sin(walk))*22 if walk is not None else 0
    c.translate(0,bob)
    legs(c,k,walk,False)
    c.save(); c.translate(0,breathe*.6)
    torso(c,who,k)
    c.save(); c.translate(0,-600); c.rotate(tilt); c.translate(0,600+breathe*.5)
    bl=1 if ((t+(0 if who=="bunny" else 1.3))%3.4)<.13 else 0
    head(c,who,k,mood,mouth_open,bl,look,t,viseme); c.restore()
    for i,side in enumerate((-1,1)): arm(c,k,side,arms[i][0],arms[i][1],point==side)
    c.restore(); c.restore()

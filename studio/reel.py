import cairo, math, subprocess, sys, numpy as np, soundfile as sf
from characters import *
from lines import LINES
W,H,FPS,SR=1080,1920,30,48000; FLOOR=1420
ease=lambda p: 1-(1-max(0,min(1,p)))**3
def pop(p): p=max(0,min(1,p)); return 1+2.7*(p-1)**3+1.7*(p-1)**2
# ---------- timeline ----------
voices=[]
for l in LINES:
    w,sr=sf.read(f"audio/{l[0]}.wav",dtype="float32")
    if w.ndim>1: w=w.mean(1)
    if sr!=SR: w=np.interp(np.arange(int(len(w)*SR/sr))*sr/SR,np.arange(len(w)),w).astype(np.float32)
    voices.append(w)
LEAD=[.15,.25,.7,.25,.25,.25,.3,.25]; TAIL=[.3,1.3,.3,.5,.45,.45,.2,1.5]
start=[0]; spk=[]
for i,v in enumerate(voices):
    spk.append(start[-1]+LEAD[i]); start.append(spk[-1]+len(v)/SR+TAIL[i])
TOTAL=start[-1]
def env(w):
    n=SR//FPS; e=np.array([np.sqrt(np.mean(w[i:i+n]**2)) for i in range(0,len(w),n)]); return np.clip(e/(np.percentile(e,90)+1e-6),0,1)
envs=[env(v) for v in voices]
def mo(i,T):
    k=int((T-spk[i])*FPS)
    if not 0<=k<len(envs[i]): return 0
    v=envs[i][k]; return 0 if v<.12 else v*(.75+.25*math.sin(T*23))
# ---------- drawing helpers ----------
def grad(c,a,b,y0=0,y1=H):
    g=cairo.LinearGradient(0,y0,0,y1); g.add_color_stop_rgba(0,*rgb(a)); g.add_color_stop_rgba(1,*rgb(b)); c.set_source(g); c.rectangle(-300,y0,W+600,y1-y0); c.fill()
def glow(c,x,y,r,col,a):
    g=cairo.RadialGradient(x,y,0,x,y,r); g.add_color_stop_rgba(0,*rgb(col,a)); g.add_color_stop_rgba(1,*rgb(col,0)); c.set_source(g); c.arc(x,y,r,0,7); c.fill()
def font(c,size): c.select_font_face("DejaVu Sans",0,1); c.set_font_size(size)
def tw(c,s,size): font(c,size); return c.text_extents(s).x_advance
def text(c,s,x,y,size,col="#ffffff",outline=0,center=True):
    font(c,size); x-=c.text_extents(s).x_advance/2 if center else 0; c.move_to(x,y)
    if outline: c.text_path(s); c.set_line_join(1); c.set_line_width(outline); c.set_source_rgba(*rgb("#120a18")); c.stroke_preserve(); c.set_source_rgba(*rgb(col)); c.fill()
    else: c.set_source_rgba(*rgb(col)); c.show_text(s)
def card(c,x,y,w,h,col,r=30,shadow=True):
    if shadow: rr(c,x+8,y+14,w,h,r); c.set_source_rgba(0,0,0,.3); c.fill()
    rr(c,x,y,w,h,r); c.set_source_rgba(*rgb(col)); c.fill()
def book(c,x,y,w,col,h=52):
    rr(c,x,y,w,h,8); fill(c,col,True,6); c.rectangle(x+18,y+10,w-30,h-20); c.set_source_rgba(1,.97,.88,.9); c.fill(); rr(c,x,y,22,h,6); fill(c,col,True,5)
ICON=cairo.ImageSurface.create_from_png("assets/icon.png")
def icon(c,x,y,r):
    c.save(); c.arc(x,y,r,0,7); c.clip(); s=2*r*1.08/256; c.translate(x-128*s,y-128*s); c.scale(s,s); c.set_source_surface(ICON,0,0); c.paint(); c.restore()
def room(c,T,night=True):
    grad(c,"#2b2a63" if night else "#3a6ea8","#6a4a86" if night else "#f0a56b",0,FLOOR)
    card(c,90,330,360,420,"#f2e6d0",24); g=cairo.LinearGradient(0,350,0,730); g.add_color_stop_rgba(0,*rgb("#0d1440" if night else "#63c3ff")); g.add_color_stop_rgba(1,*rgb("#263a7a" if night else "#d8f3ff")); rr(c,108,348,324,384,14); c.set_source(g); c.fill()
    ell(c,340,440,46,46,"#fff3b0" if night else "#ffd23f",False)
    if night:
        for n in range(14): ell(c,135+(n*83)%280,380+(n*137)%320,3+n%3,3+n%3,"#ffffff",False,.5+.5*math.sin(T*3+n))
    c.rectangle(264,348,12,384); c.rectangle(108,534,324,12); c.set_source_rgba(*rgb("#f2e6d0")); c.fill()
    card(c,650,560,350,26,"#8a5236",8)
    for n,(w,h,col) in enumerate([(40,150,"#ff8a1f"),(34,120,"#8fd8ff"),(46,170,"#d93a2b"),(30,135,"#ffc933"),(44,155,"#46b57a")]):
        rr(c,670+n*58,560-h,w,h,6); fill(c,col,True,5)
    card(c,700,330,240,150,"#ffc933",14); icon(c,820,405,66)
    grad(c,"#8b5a44","#4a2d2a",FLOOR,H)
    for n in range(-2,9): c.move_to(n*170,FLOOR); c.line_to(n*170-260+n*30,H); c.set_source_rgba(0,0,0,.18); c.set_line_width(5); c.stroke()
    c.rectangle(-300,FLOOR-12,W+600,16); c.set_source_rgba(*rgb("#3a2233")); c.fill()
def desk(c,T,books=True):
    card(c,110,1130,860,60,"#b9744a",18)
    for x in (150,880): c.rectangle(x,1190,50,240); fill(c,"#8a5236",True,6)
    c.rectangle(200,1190,680,245); fill(c,"#9c6040",True,6)
    if books:
        cols=["#d93a2b","#2f7fd1","#ffc933","#46b57a","#8a55c9","#ff8a1f"]
        for n in range(9): book(c,130+(n*13)%34,1078-n*52,210,cols[n%6])
        for n in range(6): book(c,740+(n*23)%40,1078-n*52,200,cols[(n+3)%6])
    glow(c,540,900,520,"#ffd98a",.16)
def bunny(c,T,**k): draw(c,"bunny",t=T,**k)
def teja(c,T,**k): draw(c,"teja",t=T,**k)
def camera(c,z,fx,fy):
    c.translate(540,960); c.scale(z,z); c.translate(-fx,-fy)
def waveform(c,T,x,y,w,hmax,col):
    for n in range(22):
        h=14+hmax*abs(math.sin(T*7+n*.8))*abs(math.sin(n*.37+1))
        rr(c,x+n*w/22,y-h/2,w/34,h,w/68); c.set_source_rgba(*rgb(col)); c.fill()
# ---------- scenes ----------
def s1(c,T,p,i):
    z,fy=(1.0,960) if p<.5 else (1.55,720)
    c.save(); camera(c,z+.05*p,540,fy); room(c,T)
    bunny(c,T,x=540,y=1400,scale=.92,mood="panic",mouth_open=mo(i,T),arms=((2.5,1.15+.08*math.sin(T*14)),(2.5,1.15+.08*math.sin(T*14))),tilt=.05*math.sin(T*5),shadow=False); desk(c,T); c.restore()
    if p<.5: 
        s=pop(T*3); c.save(); c.translate(540,250); c.scale(s,s); text(c,"EXAM REPU?!",0,0,108,"#ffc933",22); c.restore()
def s2(c,T,p,i):
    c.save(); camera(c,1.12+.18*p,540,900); room(c,T)
    d=ease((T-spk[i])/1.8)
    c.save(); c.rectangle(-300,0,1700,1300); c.clip(); c.translate(0,d*105); bunny(c,T,x=540,y=1400,scale=.92,mood="sleep" if d>.45 else "sad",mouth_open=mo(i,T)*.6,tilt=.38*d,arms=((.9*d+.2,-1.6*d),(.9*d+.2,-1.6*d)),shadow=False); c.restore()
    desk(c,T)
    if d>.7:
        for n in range(3):
            q=(T*.55+n/3)%1; text(c,"Z",700+q*170+20*math.sin(q*9),640-q*330,50+q*80,"#8fd8ff",10)
    c.restore(); c.rectangle(0,0,W,H); c.set_source_rgba(.03,.02,.15,.28*d); c.fill()
def s3(c,T,p,i):
    q=(T-start[i])/1.25; walking=q<1
    c.save(); camera(c,1.0+.06*p,540,960); room(c,T,False); 
    bunny(c,T,x=330,y=1430,scale=.82,mood="shock" if p<.35 else "curious",arms=((.3,.2),(.3,.2)),look=(1,0),tilt=.08)
    teja(c,T,x=1350-590*ease(q),y=1430,scale=.86,mood="happy",mouth_open=mo(i,T),walk=T*11 if walking else None,look=(-.8,0),arms=((1.5+.15*math.sin(T*5),1.2),(.2,.15)) if not walking else ((.4,.2),(.4,.2)))
    c.restore()
def s4(c,T,p,i):
    grad(c,"#0b1533","#173a6e"); glow(c,540,760,700,"#8fd8ff",.22)
    u=(T-spk[i])/(len(voices[i])/SR)
    c.save(); s=.82*(.9+.1*pop((T-start[i])*3)); c.translate(540,600); c.scale(s,s); c.translate(-540,-730)
    card(c,215,170,650,1110,"#10131f",70); card(c,238,205,604,1040,"#f5f7ff",44,False)
    text(c,"Gemini Notebook",540,305,48,"#101936")
    card(c,280,360,520,180,"#e3e8fb",26,False); text(c,"+  Add sources",540,420,40,"#3453c4")
    k=ease((u-.05)/.3)
    if k>0:
        y=1300-835*k; card(c,330,y,420,90,"#ffffff",18); card(c,348,y+15,60,60,"#d93a2b",10,False); text(c,"My_Notes.pdf",560,y+58,36,"#101936")
    card(c,300,575,480,24,"#dde1f0",12,False)
    if u>.2: card(c,300,575,max(24,480*ease((u-.2)/.35)),24,"#46b57a",12,False)
    press=.62<u<.7
    card(c,290,660+(6 if press else 0),500,130,"#ff8a1f" if u>.55 else "#c9cde0",65,not press); text(c,"Audio Overview",540,742+(6 if press else 0),48,"#ffffff")
    if u>.68:
        card(c,290,840,500,220,"#101936",30,False); waveform(c,T,315,950,450,150,"#ffc933")
        card(c,330,1100,420,76,"#e3e8fb",38,False); text(c,"Output: Telugu",540,1150,36,"#3453c4")
    if .55<u<.75:
        fx,fy=700-100*ease((u-.55)/.07),900-150*ease((u-.55)/.07)
        if press: ell(c,fx,fy-20,70,70,"#ffffff",False,.45)
        limb(c,[(fx+160,fy+260),(fx,fy)],60,CAST["teja"]["skin"])
    c.restore()
    text(c,"Illustration, not the actual screen",640,1115,28,"#aab8e8")
    c.save(); c.rectangle(0,0,W,1410); c.clip(); teja(c,T,x=185,y=1760,scale=.64,mood="happy",mouth_open=mo(i,T),arms=((.2,.1),(2.3,.6+.1*math.sin(T*4))),shadow=False,look=(.8,-.5)); c.restore()
def s5(c,T,p,i):
    z=1.0+.75*pop((T-start[i])*2.4) if p<.62 else 1.05
    c.save(); camera(c,z,540 if p<.62 else 540,800 if p<.62 else 930); room(c,T,False)
    if p<.62: bunny(c,T,x=540,y=1430,scale=.9,mood="shock",mouth_open=mo(i,T),arms=((2.6,.9),(2.6,.9)),tilt=.04*math.sin(T*9))
    else:
        bunny(c,T,x=290,y=1430,scale=.8,mood="curious",mouth_open=mo(i,T),arms=((.3,.2),(1.7,.7)),look=(1,0))
        teja(c,T,x=800,y=1430,scale=.82,mood="proud",arms=((.4,.3),(.4,.3)),look=(-1,0),tilt=.04*math.sin(T*6))
    c.restore()
    if p<.62:
        for n in range(18):
            a=n*math.pi/9+T*.4; c.move_to(540+math.cos(a)*640,800+math.sin(a)*900); c.line_to(540+math.cos(a)*900,800+math.sin(a)*1300)
            c.set_source_rgba(*rgb("#ffc933",.8)); c.set_line_width(14); c.stroke()
        text(c,"WAIT...WHAT?!",540,260,100,"#ffc933",22)
def s6(c,T,p,i):
    c.save(); camera(c,1.0+.05*p,540,960); room(c,T,False)
    bunny(c,T,x=300,y=1440,scale=.72,mood="curious",look=(1,-.4),arms=((.2,.1),(.2,.1)))
    teja(c,T,x=790,y=1440,scale=.76,mood="happy",mouth_open=mo(i,T),arms=((2.0,.7+.1*math.sin(T*5)),(.2,.15)),point=None,look=(-.5,0))
    c.restore()
    for n,(a,b,col,at) in enumerate([("FREE to use","with a Google account","#1f8f5f",.02),("Usage LIMITS","they apply on free plan","#d96a0c",.38),("AI can be WRONG","verify with your notes","#c22f2f",.66)]):
        s=pop(((T-spk[i])/(len(voices[i])/SR)-at)*5)
        if s>0:
            c.save(); c.translate(540,210+n*150); c.scale(s,s); card(c,-390,-62,780,130,col,34); text(c,a,0,-6,48,"#ffffff"); text(c,b,0,46,30,"#ffffff"); c.restore()
def brandbg(c,T):
    grad(c,"#0b1533","#1d2f6e"); glow(c,540,420,640,"#ff8a1f",.33)
    for n in range(26):
        x=(n*211)%1080; y=(n*397-T*(60+n%4*25))%1920; c.save(); c.translate(x,y); c.rotate(T+n)
        path(c,[(-14,12),(0,-18),(16,12)]); c.set_source_rgba(*rgb([BRAND["orange"],BRAND["yellow"],BRAND["ice"]][n%3],.55)); c.fill(); c.restore()
def s7(c,T,p,i):
    brandbg(c,T); s=pop((T-start[i])*2.2)
    c.save(); c.translate(540,390); c.scale(s,s); ell(c,0,0,218,218,"#ffc933",False); icon(c,0,0,205); c.restore()
    text(c,"FLUNE DEALS",540,730,100,"#ffffff",16)
    bunny(c,T,x=300,y=1420,scale=.6,mood="happy",arms=((.2,.1),(2.4,.7+.25*math.sin(T*9))),look=(.4,0))
    teja(c,T,x=780,y=1420,scale=.63,mood="wink" if p>.6 else "happy",mouth_open=mo(i,T),arms=((2.2,.8),(.2,.1)),look=(-.4,0))
def s8(c,T,p,i):
    brandbg(c,T); icon(c,540,330,140); text(c,"FLUNE DEALS",540,590,86,"#ffffff",14)
    bunny(c,T,x=360,y=1420,scale=.7,mood="happy",mouth_open=mo(i,T),arms=((2.5,.6+.3*math.sin(T*10)),(.3,.2)))
    teja(c,T,x=760,y=1420,scale=.68,mood="happy",arms=((.2,.1),(1.0,1.5)),look=(-1,0))
    s=1+.05*math.sin(T*7); c.save(); c.translate(540,720); c.scale(s,s); card(c,-200,-58,400,116,"#ffc933",58); text(c,"+  FOLLOW",0,18,52,"#101936"); c.restore()
    text(c,"@flune_deals",540,850,42,"#8fd8ff")
SC=[s1,s2,s3,s4,s5,s6,s7,s8]
def chunks(s):
    out=[];cur=[]
    for w in s.split():
        cur.append(w)
        if len(cur)==4 or w[-1] in "!?." and len(cur)>1: out.append(cur);cur=[]
    if cur: out.append(cur)
    return out
def subs(c,T,i):
    u=(T-spk[i])/(len(voices[i])/SR)
    if u<-.1: return
    words=LINES[i][3].split(); L=sum(len(w)+1 for w in words); acc=0; cur=0
    for n,w in enumerate(words):
        if u*L>=acc: cur=n
        acc+=len(w)+1
    k=0
    for ch in chunks(LINES[i][3]):
        if cur<k+len(ch): break
        k+=len(ch)
    rows=[[]]; 
    for j,w in enumerate(ch):
        if rows[-1] and tw(c," ".join([x for _,x in rows[-1]]+[w]),60)>940: rows.append([])
        rows[-1].append((k+j,w))
    y=1545
    name=CAST[LINES[i][1]]; nw=tw(c,name["name"],32)
    card(c,540-nw/2-26,y-112,nw+52,50,name["top"],25,False); text(c,name["name"],540,y-76,32,"#ffffff")
    for row in rows:
        x=540-tw(c," ".join(w for _,w in row),60)/2
        for n,w in row:
            text(c,w,x,y,60,"#ffc933" if n==cur else "#ffffff",13,False); x+=tw(c,w+" ",60)
        y+=78
def render():
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgra","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","out/mix.wav","-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-af","loudnorm=I=-14:TP=-1.5","-ar","48000","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","out/flune_episode01.mp4"],stdin=subprocess.PIPE)
    for f in range(int(TOTAL*FPS)):
        T=f/FPS; i=max(n for n in range(8) if start[n]<=T); p=(T-start[i])/(start[i+1]-start[i])
        c=cairo.Context(surf); SC[i](c,T,p,i)
        g=cairo.RadialGradient(540,900,600,540,960,1300); g.add_color_stop_rgba(0,0,0,0,0); g.add_color_stop_rgba(1,0,0,0,.42); c.set_source(g); c.paint()
        subs(c,T,i)
        if i<6: icon(c,95,110,52); text(c,"FLUNE DEALS",165,124,32,"#ffffff",8,False)
        # phoenix-coloured diagonal wipe between scenes
        for b in start[1:-1]:
            d=(T-b)/.22
            if -1<d<1:
                for n,col in enumerate((BRAND["red"],BRAND["orange"],BRAND["yellow"])):
                    x=d*1900+n*110-200; path(c,[(x,0),(x+1000,0),(x+750,H),(x-250,H)]); c.set_source_rgba(*rgb(col)); c.fill()
        surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); assert ff.wait()==0
# ---------- sound: original synthesized music + effects ----------
def mix():
    N=int(TOTAL*SR)+SR; voice=np.zeros(N,np.float32); fx=np.zeros(N,np.float32); mus=np.zeros(N,np.float32); rng=np.random.default_rng(7)
    def add(buf,at,x):
        a=int(at*SR); n=min(len(x),N-a)
        if n>0: buf[a:a+n]+=x[:n]
    t=lambda d: np.arange(int(d*SR))/SR
    def tone(f,d,dec,h=.3): x=t(d); return ((np.sin(2*np.pi*f*x)+h*np.sin(4*np.pi*f*x))*np.exp(-x*dec)*np.minimum(1,x*200)).astype(np.float32)
    def sweep(f0,f1,d): x=t(d); return (np.sin(2*np.pi*(f0*x+(f1-f0)*x*x/(2*d)))*np.sin(np.pi*x/d)).astype(np.float32)
    def whoosh(d=.4): x=t(d); n=rng.standard_normal(len(x)); n=np.convolve(n,np.ones(12)/12,"same"); return (n*np.sin(np.pi*x/d)**2).astype(np.float32)
    for i,v in enumerate(voices): add(voice,spk[i],v/(np.abs(v).max()+1e-6)*.8)
    for b in start[1:-1]: add(fx,b-.2,whoosh()*.45)
    add(fx,0,sweep(200,900,.4)*.25)
    add(fx,spk[1]+1.9,sweep(130,85,.8)*.3); add(fx,spk[1]+2.5,sweep(90,150,.6)*.2)
    for n in range(6): add(fx,start[2]+n*.2,tone(120,.1,45)*.35)
    u=len(voices[3])/SR
    add(fx,spk[3]+.05*u,sweep(300,700,.3)*.2); add(fx,spk[3]+.55*u,tone(660,.3,14)*.2); add(fx,spk[3]+.65*u,tone(1400,.08,60)*.4); add(fx,spk[3]+.68*u,tone(990,.5,7)*.25)
    add(fx,start[4]+.05,sweep(250,1200,.35)*.35)
    for k,at in enumerate((.02,.38,.66)): add(fx,spk[5]+at*len(voices[5])/SR,tone(520+k*130,.3,14)*.28)
    for k,f in enumerate((523,659,784,1047)): add(fx,start[6]+.1+k*.09,tone(f,.6,6)*.2)
    beat=60/104; chords=[(220,261.6,329.6),(174.6,220,261.6),(261.6,329.6,392),(196,246.9,293.7)]
    b=0
    while b*beat<TOTAL:
        ch=chords[(b//4)%4]; at=b*beat
        if b%4==0:
            x=t(beat*4); pad=sum(np.sin(2*np.pi*f*x) for f in ch)*np.minimum(1,x*4)*np.minimum(1,(beat*4-x)*4); add(mus,at,(pad*.12).astype(np.float32)); add(mus,at,tone(ch[0]/2,beat*3,1.5)*.5)
        add(mus,at,tone(ch[b%3]*2,.3,11,.15)*.3); add(mus,at+beat/2,tone(ch[(b+2)%3]*2,.25,14,.15)*.2)
        if b%2==0: add(mus,at,sweep(110,45,.16)*.6)
        add(mus,at+beat/2,(np.diff(rng.standard_normal(int(.04*SR)+1))*np.exp(-t(.04)*90)).astype(np.float32)*.07)
        b+=1
    k=int(.25*SR); cs=np.concatenate([[0],np.cumsum(np.abs(voice))]); lvl=(cs[np.minimum(np.arange(N)+k//2,N)]-cs[np.maximum(np.arange(N)-k//2,0)])/k
    duck=1-.6*np.clip(lvl/.05,0,1)
    out=voice+fx*.6+mus*.17*duck.astype(np.float32)
    end=int(TOTAL*SR); out=out[:end]; f=SR; out[-f:]*=np.linspace(1,0,f)
    sf.write("out/mix.wav",np.clip(out,-1,1),SR)
if __name__=="__main__":
    mix(); render(); print("length",round(TOTAL,2),[round(s,2) for s in start])

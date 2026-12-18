import cairo, sys
from characters import *
def text(c,s,x,y,size,col="#ffffff",center=True):
    c.select_font_face("DejaVu Sans",0,1); c.set_font_size(size); e=c.text_extents(s)
    c.move_to(x-(e.width/2 if center else 0),y); c.set_source_rgba(*rgb(col)); c.show_text(s)
S=cairo.ImageSurface(0,2400,2000); c=cairo.Context(S)
c.set_source_rgba(*rgb(BRAND["navy"])); c.paint()
icon=cairo.ImageSurface.create_from_png("assets/icon.png")
c.save(); c.translate(50,30); c.scale(170/256,170/256); c.set_source_surface(icon,0,0); c.paint(); c.restore()
text(c,"FLUNE DEALS  |  Character reference sheet",260,135,62,"#ffc933",False)
for row,who in enumerate(("bunny","teja")):
    k=CAST[who]; y0=240+row*830
    rr(c,40,y0,2320,800,40); c.set_source_rgba(*rgb("#16234a")); c.fill()
    text(c,k["name"],300,y0+75,58,k["accent"]); text(c,k["role"],300,y0+120,30)
    draw(c,who,300,y0+745,.58,.5,"happy",0)
    for i,(mood,mo,lab) in enumerate([("happy",.6,"happy"),("curious",0,"curious"),("shock",0,"shocked"),("panic",.4,"worried"),("sleep",0,"sleepy")]):
        cx=690+i*330
        c.save(); rr(c,cx-150,y0+40,300,370,30); c.set_source_rgba(*rgb("#243668")); c.fill_preserve(); c.clip()
        draw(c,who,cx,y0+40+630,.62,.5,mood,mo,shadow=False); c.restore(); text(c,lab,cx,y0+455,30)
    draw(c,who,700,y0+775,.3,.5,"neutral",arms=((.18,.1),(.18,.1)))
    draw(c,who,980,y0+775,.3,.5,"happy",.5,arms=((.3,.2),(2.3,.5)))
    draw(c,who,1270,y0+775,.3,.5,"proud",arms=((.2,.1),(1.5,.05)),point=1)
    draw(c,who,1570,y0+775,.3,.5,"happy",walk=1.4)
    for i,key in enumerate(("skin","hair","top","pants","shoe")):
        ell(c,1810+i*105,y0+600,42,42,k[key]); text(c,key,1810+i*105,y0+685,24)
S.write_to_png("out/flune_character_sheet.png")

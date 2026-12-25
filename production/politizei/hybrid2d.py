"""Data-driven 2D editorial scenes, not thematic scripts or a mandatory shot mix."""
import hashlib, math, random, re
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache

W,H=1080,1920
INK='#153b33'; GREEN='#155b49'; CREAM='#fff7e5'; PALE='#dce9d6'; TEAL='#4d8979'; RUST='#af604b'; GOLD='#e7b56b'; SKY='#a9cbc0'
from fatovia.muse_visual_plan import validate

@lru_cache(None)
def font(n,b=True):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def ease(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def lerp(a,b,t):return a+(b-a)*t
def box(d,b,c,r=18,outline=None,w=3):d.rounded_rectangle(tuple(round(x) for x in b),r,fill=c,outline=outline,width=w)
def line(d,p,c,w=7):d.line([(round(x),round(y)) for x,y in p],fill=c,width=w,joint='curve')
def circle(d,x,y,r,c,outline=None,w=3):d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=outline,width=w)
def label(d,text,x,y,maxwidth=680,size=57,color=INK):
    for z in range(size,31,-2):
        f=font(z);words=text.split();lines=[]
        for word in words:
            if not lines or f.getlength(lines[-1]+' '+word)>maxwidth:lines.append(word)
            else:lines[-1]+=' '+word
        if len(lines)<=2 and max(map(f.getlength,lines))<=maxwidth:
            for i,l in enumerate(lines):d.text((x,y+(i-(len(lines)-1)/2)*(z+9)),l,font=f,fill=color,anchor='mm')
            return
    raise ValueError('diagram label not legible')
def arrow(d,x,y,x2,y2,c=GREEN):
    line(d,[(x,y),(x2,y2)],c,8);a=math.atan2(y2-y,x2-x);d.polygon([(x2,y2),(x2-28*math.cos(a-.5),y2-28*math.sin(a-.5)),(x2-28*math.cos(a+.5),y2-28*math.sin(a+.5))],fill=c)

def bus(d,x,y,s=1,doors=False):
    p=lambda a,b:(x+a*s,y+b*s)
    b=lambda a,b,c,e:tuple(v for pt in (p(a,b),p(c,e)) for v in pt)
    box(d,b(-6,0,480,265),GREEN,26,INK,4)
    box(d,b(16,30,444,146),SKY,12,INK,3)
    for j in (116,218,320):line(d,[p(j,30),p(j,146)],INK,6)
    box(d,b(334,153,451,247),INK,7);box(d,b(339,158,394 if doors else 446,240),'#d2e9d8',5)
    box(d,b(10,182,295,205),PALE,6);box(d,b(370,12,446,34),GOLD,5)
    for j in (94,370):
        circle(d,*p(j,257),37*s,INK);circle(d,*p(j,257),16*s,'#a6b9aa')
    circle(d,*p(463,214),11*s,CREAM);circle(d,*p(8,218),9*s,RUST)
def tree(d,x,y,s=1):
    box(d,(x-13*s,y-20*s,x+13*s,y+150*s),'#886f54',8)
    for dx,dy,r in [(-57,-35,73),(37,-60,88),(0,-119,78)]:circle(d,x+dx*s,y+dy*s,r*s,'#6f9f7c')
def city(d,park=False):
    d.rectangle((0,0,W,H),fill='#e5ebdc');d.rectangle((0,610,W,1450),fill=SKY)
    for i,(x,h) in enumerate([(5,160),(155,280),(302,210),(465,330),(650,220),(850,260),(970,180)]):
        box(d,(x,740-h,x+110,740),'#93afa3',4)
        for j in range(4):
            for k in range(2):box(d,(x+14+k*47,760-h+j*38,x+35+k*47,781-h+j*38),'#cce0d3',2)
    d.rectangle((0,745,W,H),fill='#a9bfa8' if park else '#d2ccb8')
    if park:
        for x,y,s in [(65,760,1.3),(1010,730,1.6),(785,700,.9)]:tree(d,x,y,s)
        d.polygon([(410,900),(630,900),(980,1510),(50,1510)],fill='#d6bea0')
    else:
        d.rectangle((0,1080,W,1375),fill='#63766d')
        line(d,[(0,1068),(W,1068)],CREAM,8)
        for x in range(30,1080,180):line(d,[(x,1285),(x+92,1285)],'#cdd4c2',6)
        line(d,[(93,723),(93,1060)],INK,12);box(d,(35,710,151,815),CREAM,20,GREEN,6)
        bus(d,55,735,.15)
def indoor(d,setting):
    d.rectangle((0,0,W,H),fill='#ece1cc');d.rectangle((0,1110,W,H),fill='#c5b499')
    box(d,(92,505,445,868),SKY,14,INK,5)
    line(d,[(270,505),(270,868)],CREAM,9);line(d,[(92,689),(445,689)],CREAM,9)
    box(d,(620,790,1002,1010),TEAL,35);box(d,(609,958,1012,1052),GREEN,22)
def person(d,x,y,s,skin,shirt,hair,t,action,face=1,child=False,hand=None):
    # y=head; consistent skin/clothes; motion linked to the action, not camera.
    p=lambda a,b:(x+a*s,y+b*s);step=math.sin(t*7)*25 if action=='walk' else 0
    def limb(a,b,c,w):line(d,[p(*a),p(*b)],c,max(2,round(w*s)));circle(d,*p(*b),w*s/2,c)
    circle(d,x,y+286*s,54*s,'#a6b6a4')
    for side in (-1,1):
        limb((side*17,162),(side*27,218),'#394e4e',27);limb((side*27,218),(side*24+step*side,266),'#394e4e',23)
        box(d,(x+(side*24+step*side-15)*s,y+259*s,x+(side*24+step*side+23)*s,y+275*s),INK,8)
    box(d,(x-45*s,y+73*s,x+45*s,y+176*s),shirt,20,INK,3)
    circle(d,*p(0,30),42*s,hair,INK,2);circle(d,*p(face*5,37),34*s,skin,INK,2)
    for off in (-13,13):circle(d,*p(off+face*6,34),3.9*s,INK)
    line(d,[p(face*4,49),p(face*12,49)],INK,3)
    for side in (-1,1):
        arm=(side*42,91);end=(side*49,160)
        if side==face and hand is not None:
            elbow=(side*63,124);limb(arm,elbow,shirt,19)
            line(d,[p(*elbow),hand],skin,round(13*s));circle(d,*hand,7*s,skin,INK,2)
        else:
            limb(arm,(side*55,126),shirt,19);limb((side*55,126),end,skin,13)
def illustration(d,s,t):
    setting=s['setting'];act=s['action'];cast=s['cast'];u=ease(t/2.6)
    rng=random.Random(cast)
    skin=rng.choice(['#916048','#b77e58','#704b3a']);shirt=rng.choice([TEAL,'#b76453','#537b9c'])
    second=rng.choice(['#a86d49','#daa17d'])
    if setting in ('street','park'):
        city(d,setting=='park')
        if setting=='street':
            bus(d,lerp(1100,505,u) if act=='wait' else 505,778,1.05,doors=act=='tap')
        else:
            # A rear bus lane establishes contact with the landscape; no bus over the grass.
            d.rectangle((0,780,W,910),fill='#657970')
            line(d,[(0,903),(W,903)],CREAM,6)
            for xx in range(45,1080,200):line(d,[(xx,850),(xx+100,850)],'#cdd4c2',5)
            bus(d,810-u*190,784,.42)
    elif setting=='bus':
        d.rectangle((0,0,W,H),fill='#dae5d6');box(d,(35,480,1045,850),SKY,16,GREEN,8)
        line(d,[(540,480),(540,850)],GREEN,14);box(d,(670,875,1018,1070),TEAL,24)
        line(d,[(930,460),(930,1190)],GOLD,15);d.rectangle((0,1160,W,H),fill='#a7b8a7')
    else:indoor(d,setting)
    adultx=lerp(330,425,u) if act=='walk' else 340
    childx=adultx-150
    if act=='tap':
        # Close to a ticket validator: card moves with the hand; no fabricated balance or fare.
        box(d,(558,720,713,1068),INK,18);box(d,(577,740,696,858),GOLD,10);circle(d,635,786,25,TEAL)
        hx,hy=lerp(430,590,u),lerp(956,820,u)
        person(d,adultx,730,1.19,skin,shirt,'#302b27',t,'tap',1,hand=(hx,hy))
        box(d,(hx-27,hy-15,hx+24,hy+12),CREAM,5,INK,2)
    else:
        hand=(adultx+79,875) if act in ('consider','wait') else None
        person(d,adultx,729,1.18,skin,shirt,'#302b27',t,act,1,hand=hand)
        if hand:box(d,(hand[0]-15,hand[1]-25,hand[0]+18,hand[1]+25),CREAM,5,INK,3)
    person(d,childx,855,.74,second,GOLD,'#472e2a',t,act,1,child=True)
    if setting=='park':
        tree(d,92,1010,.65);box(d,(650,1050,952,1104),'#856749',9);line(d,[(690,1104),(690,1170)],INK,9);line(d,[(914,1104),(914,1170)],INK,9)

def diagram(d,s,t):
    d.rectangle((0,0,W,H),fill=PALE);d.rectangle((0,1310,W,H),fill='#c0d6c3')
    labels=s['labels'];n=len(labels);layout=s['layout'];u=ease(t/1.5)
    if layout=='calendar':
        box(d,(140,560,940,1180),CREAM,28,INK,4);box(d,(140,560,940,675),GREEN,28)
        label(d,labels[0],540,617,700,47,CREAM)
        for j,l in enumerate(labels[1:]):
            x=540+(j-(n-2)/2)*(700/max(2,n-1));box(d,(x-140,735,x+140,975),TEAL if u>.3*j else '#bdcab9',20)
            label(d,l,x,850,250,46,CREAM)
        return
    if layout=='compare':
        y=600
        for j,l in enumerate(labels):
            yy=y+j*min(165,640/n);box(d,(155,yy,925,yy+125),CREAM,22,TEAL if j%2==0 else RUST,5)
            label(d,l,540,yy+62,720,48)
        return
    # Ordered nodes, never quantitative bars unless data explicitly supplied (labels alone).
    y0=560;gap=min(195,690/max(1,n-1))
    for j,l in enumerate(labels):
        y=y0+j*gap;active=ease(t*1.7-j*.28)
        focus=min(n-1,int(max(0,t)//2.2))
        bg=GREEN if j==focus else CREAM
        box(d,(170,y,910,y+100),bg,22,INK,3)
        label(d,l,540,y+50,680,46,CREAM if j==focus else INK)
        if j<n-1:
            yy=y+102;arrow(d,540,yy,540,lerp(yy+8,y+gap-8,max(.35,active)),RUST if layout=='steps' and j==n-2 else GREEN)

def make_scene(plan):
    specs=plan['visuals']
    def scene(t,kind,dt):
        s=specs[kind];im=Image.new('RGB',(W,H),CREAM);d=ImageDraw.Draw(im)
        if s['layout']=='illustration':illustration(d,s,dt)
        else:diagram(d,s,dt)
        return im
    return scene

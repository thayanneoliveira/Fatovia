"""Reusable, explicitly selected editorial contexts. No inference of official marks."""
from PIL import Image, ImageDraw
import math, hashlib
from functools import lru_cache
from .hybrid2d import W,H,INK,GREEN,CREAM,PALE,TEAL,SKY,RUST,GOLD,box,line,circle,label,person,ease,bus,tree,city

CONTEXTS={'service_queue','service_counter','sign_detail','sign_limit','transit_entry','report_phone','public_record','worksite','civic_desk','clinic','town_square'}

@lru_cache(maxsize=6)
def backdrop(top,bottom):
    from PIL import ImageColor
    a=ImageColor.getrgb(top); b=ImageColor.getrgb(bottom)
    im=Image.new('RGB',(1,H)); im.putdata([tuple(round(a[i]+(b[i]-a[i])*y/(H-1)) for i in range(3)) for y in range(H)])
    return im.resize((W,H))

def room_floor(d,y=1050):
    d.polygon([(0,y),(1080,y),(1080,H),(0,H)],fill='#c3b8a3')
    for x in range(-1350,2300,390):line(d,[(540,y),(x,H)],'#aa9f8e',3)
    for yy in (1120,1260,1490,1840):line(d,[(0,yy),(1080,yy)],'#ad9f90',3)

def window(d,x,y,w,h):
    box(d,(x-12,y-12,x+w+12,y+h+12),'#879a90',12)
    box(d,(x,y,x+w,y+h),'#a6ced0',10)
    d.polygon([(x+7,y+8),(x+int(w*.44),y+8),(x+w-8,y+h-8),(x+int(w*.56),y+h-8)],fill='#c5e0df')
    line(d,[(x+w/2,y),(x+w/2,y+h)],'#e5ede0',12)
    line(d,[(x,y+h*.55),(x+w,y+h*.55)],'#e5ede0',9)
    box(d,(x-24,y+h,x+w+24,y+h+24),'#a0a79c',8)

def plant(d,x,y,z=1):
    box(d,(x-43*z,y-12*z,x+43*z,y+125*z),'#9b715e',16)
    for dx,dy in [(-70,-104),(77,-93),(0,-160),(-42,-162),(38,-180)]:
        line(d,[(x,y+12*z),(x+dx*z,y+dy*z)],GREEN,max(2,int(8*z)))
        d.ellipse((x+(dx-29)*z,y+(dy-34)*z,x+(dx+29)*z,y+(dy+34)*z),fill=('#507d61' if dx>0 else '#739c75'))
    box(d,(x-55*z,y-20*z,x+55*z,y+13*z),'#b18a70',11)

def actor_detail(d,x,y,z,colors,t,action,hand,style):
    skin,shirt,hair=colors; walk=action=='walk'
    p=lambda a,b:(x+a*z,y+b*z)
    def seg(a,b,c,w):line(d,[p(*a),p(*b)],c,max(2,round(w*z)));circle(d,*p(*b),w*z/2,c)
    phase=math.sin(t*7) if walk else .06*math.sin(t*2.3)
    d.ellipse((x-45*z,y+265*z,x+55*z,y+283*z),fill='#9f9c8c')
    for side in (-1,1):
        knee=(side*18,216+max(0,phase*side)*10); foot=(side*17+phase*side*21,268)
        seg((side*16,159),knee,'#3b4e53',24);seg(knee,foot,'#35464c',20)
        box(d,(x+(foot[0]-14)*z,y+258*z,x+(foot[0]+24)*z,y+274*z),'#253a37',8)
    box(d,(x-35*z,y+73*z,x+42*z,y+166*z),shirt,21)
    d.polygon([p(-30,78),p(-35,165),p(-12,167),p(-7,80)],fill='#ffffff' if style==3 else '#53665d')
    # shirt seam and neckline, contour softly contrasted rather than hard stick limbs
    line(d,[p(-10,76),p(5,85),p(25,76)],'#edd4ba',3)
    if style==1:box(d,(x+15*z,y+95*z,x+37*z,y+120*z),CREAM,5)
    box(d,(x-13*z,y+50*z,x+15*z,y+80*z),skin,9)
    circle(d,*p(0,31),31*z,hair)
    if style==0:
        box(d,(x-33*z,y+17*z,x-12*z,y+69*z),hair,11)
        circle(d,*p(-24,50),13*z,hair)
    d.ellipse((x-23*z,y+11*z,x+29*z,y+65*z),fill=skin)
    d.pieslice((x-29*z,y+1*z,x+30*z,y+40*z),180,360,fill=hair)
    circle(d,*p(-18,42),6*z,skin)
    # Preserve facial landmarks inside the contour; nose stays between the eyes and mouth.
    circle(d,*p(-2,34),2.4*z,INK);circle(d,*p(14,34),2.2*z,INK)
    line(d,[p(8,35),p(12,43),p(7,45)],'#805944',2)
    line(d,[p(3,53),p(15,52)],'#5a443a',2)
    for side in (-1,1):
        elbow=(side*45+phase*side*8,119)
        seg((side*33,88),elbow,shirt,17)
        if side==1 and hand:
            line(d,[p(*elbow),hand],skin,round(12*z));circle(d,*hand,7*z,skin)
        else:seg(elbow,(side*39+phase*side*12,160),skin,12)
    if style==2:
        # Everyday object relevant to a waiting or walking adult, not an ID or result.
        line(d,[p(-28,83),p(37,155)],'#745a46',5)
        box(d,(x+23*z,y+125*z,x+53*z,y+172*z),'#967451',8)

def shot(s,t,sign=None):
    context=s['setting']; a=ease(t/2.7)
    im=backdrop('#eef1e5','#c1d0be').copy(); d=ImageDraw.Draw(im)
    cast=s.get('cast','')
    identity=f'{s.get("_edition_style","")}:{cast}'
    lead=int.from_bytes(hashlib.sha256(identity.encode()).digest()[:2],'big')%4 if cast else 0
    def actor(x,y=735,z=1.8,style=0,action='wait',hand=None,primary=False):
        colors=[('#ad7655','#95594c','#3b2d26'),('#784b35','#4b7193','#201f20'),('#d1a080','#49634d','#61514b'),('#8c5d48','#e0b56d','#1e2629')]
        style=lead if primary else (style+lead)%4
        skin,shirt,hair=colors[style]
        actor_detail(d,x,y,z,(skin,shirt,hair),t,action,hand,style)
    def sign_at(cx,y,width):
        if sign is None: raise ValueError('official sign required; never synthesize one')
        src=sign(width); x=round(cx-width/2)
        box(d,(x-12,y-12,x+width+12,y+src.height+12),CREAM,10,INK,3)
        im.paste(src,(x,y))
    if context=='service_queue':
        room_floor(d,1040)
        window(d,68,420,300,395);window(d,425,420,184,395)
        # Bench, reception partitions, poster and ceiling lighting establish place/depth.
        box(d,(30,866,340,960),'#6c817b',19);box(d,(44,947,330,993),'#406963',11)
        for xx in (72,298):line(d,[(xx,990),(xx,1050)],INK,9)
        box(d,(710,430,986,655),'#a4b5a6',13);label(d,'Recepção',848,505,246,40)
        for i in range(3):line(d,[(755,555+i*22),(940,555+i*22)],'#e8eddf',6)
        box(d,(290,335,760,364),'#fbf6de',15)
        plant(d,970,1100,1.1)
        actor(840,610,1.38,1)
        box(d,(634,830,1080,1140),GREEN,25)
        label(d,'ATENDIMENTO',838,876,365,40,CREAM)
        for x,y,z,style in [(160,705,1.58,2),(370,752,1.72,0),(560,780,1.75,3)]:
            actor(x+25*a,y,z,style,'walk' if t<2.6 else 'wait',primary=x==370)
        line(d,[(86,1250),(994,1250)],CREAM,7)
    elif context=='sign_detail':
        d.rectangle((0,390,W,1250),fill='#c7d8ce')
        for x in range(0,W,140): line(d,[(x,430),(x,1240)],'#bdcfc6',3)
        label(d,'ATENDIMENTO',540,485,800,62)
        sign_at(540,600,790)
    elif context=='sign_limit':
        d.rectangle((0,385,W,1370),fill='#d7e0d1')
        sign_at(285,610,385)
        # A separate question about real service, never draw on the legal symbol.
        box(d,(570,585,993,958),CREAM,28,INK,4)
        label(d,'ATENDIMENTO',780,675,370,40)
        circle(d,782,810,74,PALE,INK,3)
        label(d,'?',782,810,125,82)
        label(d,'Sinalização',285,1055,460,49)
        label(d,'Direito aplicado?',780,1055,430,47)
    elif context=='service_counter':
        room_floor(d,1080)
        window(d,60,420,365,338)
        box(d,(25,830,235,883),'#927d62',10);plant(d,105,930,.76)
        line(d,[(500,395),(500,1100)],'#aab7a8',7)
        box(d,(456,365,970,399),'#faf3d9',12)
        d.polygon([(565,1030),(1035,1000),(1080,1037),(625,1080)],fill='#4a7e69')
        if sign:sign_at(780,445,305)
        actor(760,690,1.65,1,'consider')
        actor(235+60*a,740,1.85,0,'consider',(420+70*a,990),primary=True)
        d.polygon([(570,1020),(1030,1000),(1080,1035),(1080,1310),(570,1238)],fill=TEAL,outline=INK)
        box(d,(538,1000,1080,1040),INK,12)
        box(d,(735,870,960,1000),INK,12)
        box(d,(750,885,945,982),SKY,8)
        for j in range(3):line(d,[(780,908+j*18),(916,908+j*18)],GREEN,4)
        box(d,(630,956,730,995),CREAM,6)
    elif context=='transit_entry':
        d.rectangle((0,1050,W,H),fill='#bcc3bf')
        for i in range(6):box(d,(i*185-20,450-(i%3)*70,i*185+135,670),'#99aba9',7)
        for i in range(4):line(d,[(250+i*200,450),(250+i*200,660)],'#dce5dc',4)
        d.rectangle((0,1250,W,H),fill='#697773')
        line(d,[(0,1248),(1080,1248)],GOLD,12)
        for x in range(0,W,180):line(d,[(x,1360),(x+95,1360)],CREAM,7)
        box(d,(70+28*a,465,1000+28*a,1110), '#3c6b80',35,INK,6)
        box(d,(104+28*a,520,650+28*a,850),SKY,12,INK,4)
        for x in (270,450):line(d,[(x+28*a,535),(x+28*a,838)],INK,8)
        box(d,(720+28*a,520,969+28*a,1105),INK,8)
        box(d,(748+28*a,546,937+28*a,1080),'#d7e6df',8)
        for x in (248,831):
            circle(d,x+28*a,1123,60,INK);circle(d,x+28*a,1123,28,'#c3c6be')
        for k in range(3):line(d,[(785+28*a,901+k*55),(909+28*a,901+k*55)],'#91afa6',6)
        box(d,(82+28*a,1008,670+28*a,1035),GOLD,9)
        if sign:sign_at(528+28*a,867,216)
        actor(135+95*a,735,1.68,2,'walk' if t<2.6 else 'wait',primary=True)
    elif context=='report_phone':
        d.rectangle((0,385,W,1390),fill='#d8bca4')
        d.polygon([(0,1040),(1080,925),(1080,H),(0,H)],fill='#a88260')
        box(d,(190,445,890,1280),INK,65)
        box(d,(220,492,860,1217),CREAM,34)
        label(d,'REGISTRAR',540,579,520,57)
        for j in range(3):
            y=672+j*124; box(d,(270,y,810,y+87),PALE,14)
            label(d,('Local','Sinalização','Observação')[j],540,y+43,490,45)
        line(d,[(825,1305),(760,1130),(730-95*a,1030)],'#b77d5d',72)
        circle(d,730-95*a,1030,37,'#b77d5d')
    elif context=='public_record' or context=='civic_desk':
        d.rectangle((0,480,W,H),fill='#b98f69')
        for j in range(9):line(d,[(0,530+j*105),(1080,510+j*105)],'#a9805e',3)
        # Foreground desk accessories, distinct paper vs digital views.
        box(d,(30,400,235,560),'#78644f',12);box(d,(50,420,218,541),PALE,8)
        circle(d,973,450,72,CREAM);circle(d,973,450,47,'#8b6347');circle(d,1039,450,22,CREAM)
        box(d,(855,1250,1050,1350),GREEN,18)
        if context=='civic_desk':
            box(d,(110,520,970,1200),CREAM,20,INK,4)
            label(d,'ORÇAMENTO',540,610,730,65)
            for j in range(4):line(d,[(187,720+j*94),(885,720+j*94)],'#aac0ad',6)
            line(d,[(820,1290),(695,1070),(610+110*a,955)],'#9c6749',70)
            line(d,[(610+110*a,955),(520+110*a,872)],INK,19)
        else:
            box(d,(105,475,975,1180),INK,35)
            box(d,(132,505,948,1147),CREAM,19)
            label(d,'INDICAÇÕES',540,592,735,60)
            for j,item in enumerate(('Quem indicou?','Qual cidade?','Qual obra?','Foi entregue?')):
                y=680+j*112;box(d,(190,y,890,y+86),PALE,12)
                label(d,item,540,y+44,650,43)
            line(d,[(145,1195),(910,1195)],SKY,12)
    elif context=='worksite' or context=='town_square':
        d.rectangle((0,585,W,H),fill='#c7c3ad'); d.rectangle((0,390,W,585),fill=SKY)
        d.polygon([(0,1440),(425,700),(675,700),(1080,1440),(1080,H),(0,H)],fill='#e1c6a3')
        line(d,[(0,1437),(425,700)],'#9a9b83',5);line(d,[(675,700),(1080,1437)],'#9a9b83',5)
        for x,h in [(80,70),(300,110),(550,145),(850,180)]:box(d,(x,585-h,x+175,585),'#a3b5aa',6)
        tree(d,95,850,.9); tree(d,1000,850,.88)
        for xx,yy in [(104,1020),(960,978),(50,1310),(1007,1320)]:
            for j in range(4):circle(d,xx+j*16,yy+(j%2)*19,20,'#92a87b')
        line(d,[(90,710),(90,1040)],INK,9);circle(d,90,705,24,GOLD)
        if context=='worksite':
            # Scaffolding, incomplete masonry, cones and a wheelbarrow make it a worksite.
            for xx in (295,420,545,670,795):line(d,[(xx,600),(xx,1060)],'#736c5e',10)
            for yy in (685,850,1050):line(d,[(290,yy),(800,yy)],'#736c5e',10)
            line(d,[(295,850),(420,685)],'#91836d',7);line(d,[(670,685),(795,850)],'#91836d',7)
            for i in range(3):
                x=345+i*158;box(d,(x,868,x+145,1040),'#bc8b65',8,INK,3)
                for yy in range(898,1038,34):line(d,[(x+5,yy),(x+140,yy)],'#e5b38b',4)
            for xx in (96,958):
                d.polygon([(xx-36,1270),(xx,1165),(xx+36,1270)],fill=RUST);box(d,(xx-50,1270,xx+50,1288),INK,4)
            box(d,(710,1125,883,1188),TEAL,9);circle(d,856,1198,24,INK)
            line(d,[(710,1148),(655,1118)],INK,10)
            for x in (110,930):line(d,[(x,1020),(x,1260)],INK,15)
            for y in (1060,1135):line(d,[(110,y),(930,y)],RUST,26)
            actor(578+55*a,652,1.68,3,'walk' if t<2.6 else 'wait',primary=True)
        else:
            box(d,(370,900,720,960),'#8a7352',9)
            for x in (405,690):line(d,[(x,958),(x,1050)],INK,12)
            actor(200+170*a,808,1.85,0,'walk',primary=True)
            actor(842,780,1.8,2)
    elif context=='clinic':
        d.rectangle((0,1020,W,H),fill='#c5d5d5')
        box(d,(100,485,980,1135),CREAM,25,INK,4)
        box(d,(160,550,920,652),'#4a7a82',15)
        label(d,'UNIDADE DE SAÚDE',540,600,720,47,CREAM)
        box(d,(433,728,651,1135),SKY,12,INK,3)
        window(d,160,785,195,238);window(d,718,785,195,238)
        line(d,[(540,732),(540,1120)],CREAM,9)
        box(d,(78,1090,1000,1125),'#617e75',8)
        plant(d,933,1175,.8)
        actor(264+90*a,780,1.64,1,'walk',primary=True)
    else:raise ValueError('unknown context')
    return im


"""Indulto: original warm household / restrained justice visual narrative.
All imagery simulated, no real names, no release implied. Shared 4x MSAA.
"""
from market import ctx,fb,program,transform,ball,cube,I,W,H
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from math import sin,cos,pi
import numpy as np
import market

def ease(x):
    x=max(0,min(1,x));return x*x*(3-2*x)

def camera(x,y,z,t):
    f=2.05
    vp=np.array([[f*16/9,0,0,0],[0,f,0,0],[0,0,-1.002,-.2002],[0,0,-1,0]],dtype='f4')
    program['vp'].write((vp@transform(-x+.035*sin(t),-y,-z)).T.tobytes())

def person(t,x,y,z,role,gesture=0,angle=0):
    # Different age, silhouette, wardrobe, face and hair per role.
    style={
      'mother':('ab7257','716969','a65b49',.79,.78),
      'relative':('80513c','252328','47718b',.85,.90),
      'victim_family':('cd9b7b','3e292a','737d68',.78,.83),
      'officer':('ae896c','2b3035','334b60',.94,1.02),
      'judge':('be8a70','b6aaa0','31313e',.88,.92),
      'defense':('84563f','251d21','35766c',.74,.83),
      'prosecution':('d49a7b','5b3d2d','7a6142',.82,.91),
    }
    skin,hair,shirt,head,body=style[role]
    p=transform(x,y,z,0,angle+.033*sin(t),.01*sin(t*1.8))
    ball(0,-.67,0,.85*body,1.08,.48,shirt,p)
    ball(0,.36,.04,.29,.33,.29,skin,p)
    for side in (-1,1):
        ball(side*.28,-1.52,.07,.24,.68,.25,'2d3945',p)
        ball(side*.28,-2.05,.2,.26,.15,.35,'263137',p)
    face=p@transform(0,1.03,.11,.025*sin(t*1.7)-.035,.08*sin(t),.055*cos(t*2))
    ball(0,.08,-.10,head*.81,head,.68,hair,face)
    if role=='mother':
        ball(-.42,.57,-.12,.33,.38,.31,hair,face)
        ball(.43,.57,-.10,.33,.38,.31,hair,face)
        ball(0,.83,-.2,.32,.32,.32,hair,face)
    ball(0,-.02,.12,head*.74,head*.84,.60,skin,face)
    for side in (-1,1):
        ball(side*head*.74,.01,.02,.105,.16,.10,skin,face)
        blink=max(.10,min(1,abs((t+.4)%4.2-2.1)*10))
        ball(side*.23,.04,.69,.104,.073*blink,.045,'eee9da',face)
        ball(side*.23-.015,.03,.733,.051,.055*blink,.025,'263137',face)
        ball(side*.23,.215,.66,.13,.028,.035,hair,face,side*.10)
        if role=='mother' and blink>.2:
            # Thin glasses frames: four edges sit flush in the face plane.
            cx=side*.23
            for yy in (-.066,.137):cube(cx,yy,.741,.15,.011,.016,'5d4937',face)
            for xx in (-.153,.153):cube(cx+xx,.035,.741,.011,.101,.016,'5d4937',face)
    if role=='mother':cube(0,.043,.741,.078,.011,.016,'5d4937',face)
    ball(0,-.135,.73,.087,.087,.075,skin,face)
    ball(0,-.31,.66,.095,.026,.026,'754b46',face)
    # Moving elbows and hands, physically located beside torso.
    for side in (-1,1):
        arm=p@transform(side*.66,-.47,.12,side*(.25+.12*sin(t+side)))
        ball(0,-.14,0,.215,.52,.24,shirt,arm)
        fore=arm@transform(0,-.52,.12,-side*(.70+gesture*.45))
        ball(0,-.13,.10,.164,.38,.17,skin,fore)
        ball(0,-.41,.17,.16,.175,.14,skin,fore)
    return p

def kitchen():
    cube(0,.3,-4,7,5,.1,'77594b')
    cube(0,-2.25,-.2,7,.12,6,'a27753')
    # Night through window, with cool moon, warm interior.
    cube(-1.4,.8,-3.77,1.3,1.4,.08,'c9aa81')
    cube(-1.4,.8,-3.65,1.17,1.26,.04,'263c61')
    ball(-.95,1.52,-3.58,.22,.22,.04,'fff1be')
    for x in (-2.55,-1.4,-.25):cube(x,.8,-3.57,.048,1.25,.035,'93724e')
    cube(-1.4,.8,-3.56,1.17,.06,.04,'93724e')
    for x in (-2.4,-1.8):
        cube(x,-1.36,-3.0,.31,.65,.4,'9f6c48')
    cube(1.82,-1.28,-3.1,.94,.7,.46,'5c7866')
    for x in (1.42,2.18):cube(x,-1.15,-2.61,.03,.25,.03,'d3b581')
    cube(1.82,-.53,-3.1,1.02,.07,.51,'e5c29d')
    # Tiny festive tree in the back, not a stock slide.
    for j in range(5):
        ball(2.5,-.7+j*.29,-3.05,.46-j*.074,.26,.42-j*.064,'40643d')
        for k in (-1,1):ball(2.5+k*(.23-j*.035),-.65+j*.29,-2.72,.045,.045,.045,'e2a764')
    ball(2.5,.82,-3,.095,.095,.09,'f6c45e')
    cube(0,-1.03,.05,1.83,.10,1.02,'825538')
    cube(0,-.91,.05,1.8,.025,.98,'d5b390')
    for x in (-1.55,1.55):cube(x,-1.68,.4,.075,.63,.075,'6d4d37')

def plate(x,z):
    ball(x,-.82,z,.42,.051,.40,'f7eede')
    ball(x,-.78,z,.32,.026,.31,'c9d8c7')
    cube(x+.54,-.78,z,.028,.025,.3,'b6c3c0')
    cube(x-.54,-.78,z,.025,.025,.3,'b6c3c0')

def phone(x,y,z,lit=False):
    p=transform(x,y,z,.07,0,.92)
    cube(0,0,0,.21,.40,.043,'29383d',p)
    cube(0,0,.052,.185,.34,.008,'8aafac' if lit else '455451',p)
    if lit:
        for j in range(3):cube(0,.17-j*.12,.065,.125,.025,.004,'d8eedc',p)
    cube(0,.335,.06,.065,.012,.01,'252f34',p)

@lru_cache(None)
def text_tex(key):
    labels={
      'INDULTO_PENA':('PENA','CUMPRIMENTO'),
      'INDULTO_REGISTRO':('CONDENAÇÃO','REGISTRO'),
      'INDULTO_CAL':('DEZEMBRO','25'),
      'INDULTO_EXCL':('IMPEDITIVOS','VERIFICAR'),
      'INDULTO_REQUIS':('REQUISITOS','CONFERIR'),
      'INDULTO_DEC':('DECISÃO','INDIVIDUAL'),
      'INDULTO_OCOR':('OCORRÊNCIA','NÃO É DECISÃO'),
      'INDULTO_SANC':('SANÇÃO','RECONHECIDA'),
      'INDULTO_5':('5 ANOS','PENA'),
      'INDULTO_1':('12 MESES','1/5'),
    }
    im=Image.new('RGB',(760,500),'#f2e5cc'); d=ImageDraw.Draw(im)
    f='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    a,b=labels[key]
    d.rectangle((0,0,760,120),fill='#234a45')
    d.text((380,60),a,font=ImageFont.truetype(f,44),anchor='mm',fill='#fff7e4')
    d.text((380,293),b,font=ImageFont.truetype(f,50 if len(b)>7 else 74),anchor='mm',fill='#263e37')
    if key=='INDULTO_CAL':d.ellipse((296,210,464,376),outline='#a45e4a',width=10)
    tex=ctx.texture(im.size,3,im.tobytes());tex.build_mipmaps();return tex
original_paper=market.paper
market.paper=lambda key:text_tex(key) if key.startswith('INDULTO_') else original_paper(key)
def label(key,x,y,z,w=1.1,h=.7,angle=0):
    p=transform(x,y,z,angle)
    cube(0,0,0,w,h,.045,'e9ddc3',p,0,key)

def cabinet():
    cube(0,.1,-4,8,5,.1,'687674');cube(0,-2.25,-.1,8,.13,6,'4d5355')
    for x in (-1.9,0,1.9):
        cube(x,.0,-3.4,.83,1.75,.45,'394f53')
        for j in range(4):
            cube(x,1.2-j*.76,-2.92,.73,.31,.03,'85908a')
            cube(x,1.25-j*.76,-2.86,.20,.045,.035,'c9b584')
    cube(0,-1.04,-.3,1.75,.12,.75,'a68965')

def gate():
    cube(0,.0,-3.6,8,5,.11,'777e81');cube(0,-2.25,-.1,8,.13,6,'535b62')
    cube(0,.0,-2.6,1.65,2.20,.16,'313f47')
    cube(0,.0,-2.36,1.41,2.01,.03,'18262e')
    for j in range(-5,6):
        cube(j*.27,0,-2.23,.06,2,.075,'83969b')
    for y in (-1.27,1.12):cube(0,y,-2.15,1.52,.075,.07,'65747c')
    cube(1.45,.06,-2.02,.14,.24,.07,'b9a277')
    ball(1.47,.07,-1.93,.055,.055,.026,'463c32')

def folder(x,y,z,t,marks=False):
    p=transform(x,y,z,-.08+.025*sin(t),.04*sin(t/2))
    cube(0,0,-.07,.87,1.06,.06,'a7875a',p)
    cube(0,0,.006,.79,.98,.035,'e9e3d5',p)
    for j in range(5):
        yy=.65-j*.31
        cube(-.12,yy,.055,.47,.025,.018,'899a8e',p)
        cube(-.62,yy,.06,.048,.048,.015,'718b7e',p)
        if marks and t>j*.3:
            for a in (-.75,.75):cube(.56,yy,.08,.08,.018,.02,'ad514a',p,a)
    return p

def room_court():
    cube(0,.3,-4,8,5,.1,'978d7e');cube(0,-2.25,-.1,8,.13,6,'735e4d')
    for x in (-2.6,2.6):cube(x,.1,-3.1,.19,2.2,.19,'c5b394')
    for k in (-1,0,1):cube(k*1.3,.8,-3.75,.55,.87,.035,'b3a086')
    cube(0,-.96,.0,1.9,.53,.66,'785438')
    cube(0,-.38,.0,1.95,.065,.72,'b98d61')
    for x in (-1.3,0,1.3):cube(x,-.98,.69,.59,.38,.035,'946943')

def years(dt,filled):
    cube(0,.0,-4,8,5,.12,'415d59');cube(0,-2.2,-.1,8,.13,6,'56716a')
    # 60 equal month blocks grouped in five years; first column fills only on one-fifth beat.
    for i in range(5):
        x=(i-2)*.57
        for j in range(12):
            active=i==0 and filled and j<max(1,round(12*ease(dt/2.2)))
            if filled or dt>.08*(j+i*2):cube(x,-.82+j*.126,.82,.224,.05,.22,'d4b858' if active else '98aaa0')
        cube(x,-.97,.82,.24,.045,.25,'b9be9f')
    label('INDULTO_1' if filled else 'INDULTO_5',0,1.38,.55,1.24,.53)

def original_scene(t,kind,dt):
    fb.use();ctx.clear(.14,.20,.23,1,depth=1)
    if kind in ('opening','mother','calendar','question','ending'):
        camx=0;camy=.25;dist=8.1
        if kind=='opening':camy=.62;dist=7.15
        elif kind=='mother':camx=-.34;camy=.98;dist=5.7
        elif kind=='calendar':camx=-.72;camy=.12;dist=5.55
        elif kind=='question':camx=.48;camy=-.56;dist=4.7
        elif kind=='ending':camx=.07;camy=.65;dist=6.45
        camera(camx,camy,dist-.09*min(dt,2),t);kitchen()
        person(t,.04,.02,-.95,'mother',ease(dt),.06 if kind!='mother' else -.16)
        for x in (-.89,.77):plate(x,.32)
        phone(.52,-.73+.12*ease(dt/1.1) if kind=='ending' else -.73,.79,kind=='ending' and dt>1.1)
        if kind=='calendar':
            label('INDULTO_CAL',-.91,-.21,.68,.62,.48)
            
        elif kind=='question':
            # The empty plate and phone carry the question; not a smiling outcome.
            ball(-.89,-.75,.3,.053,.022,.045,'c9d8c7')
            if (dt%2)<.7:cube(.55,-.56,.82,.14,.012,.018,'dbd7ad')
    elif kind=='record':
        camera(0,.2,7.75,t);cabinet()
        label('INDULTO_REGISTRO',-.70,.42,.95,.62,.79)
        label('INDULTO_PENA',.70,.42,.83-.18*ease(dt/1.6),.62,.79,-.03*sin(dt))
        for j in range(5):
            cube(.70,-.79+j*.15,.97,.37,.05,.07,'d3b965' if j>2 else '88a39a')
    elif kind in ('gate','exclusion','leadership','remaining'):
        camera(0,.2,7.8-.07*min(dt,2),t);gate()
        if kind=='gate':
            person(t,-.57,.0,-.65,'officer',.2,-.10)
        elif kind in ('exclusion','leadership'):
            if kind=='exclusion':folder(.16,.14,.85,dt,True)
            else:
                person(t,-.78,.08,-.4,'officer',ease(dt/1.4),-.16)
                label('INDULTO_EXCL',.73,.52,.95,.62,.49)
                for a in (-.75,.75):cube(.73,-.49,.88,.27,.05,.035,'ae5549',I,a)
        else:
            # Locked gate remains shut throughout. Show lock detail and agent checking the latch.
            person(t,-.9,.05,-.65,'officer',ease(dt/1.2),.22)
            p=transform(.70,.14,.96)
            ball(0,.23,0,.24,.30,.075,'c2b07b',p)
            ball(0,.23,.07,.14,.21,.08,'465053',p)
            cube(0,-.12,.12,.29,.23,.13,'b9a06a',p)
            cube(0,-.13,.27,.042,.07,.01,'41484e',p)
    elif kind in ('five','requirements','one_fifth'):
        camera(0,.15,7.7,t)
        if kind=='requirements':
            cube(0,0,-4,8,5,.1,'415d59');cube(0,-2.2,-.1,8,.13,6,'56716a')
            folder(0,.07,.75,dt,False)
            label('INDULTO_REQUIS',0,1.29,.55,1.04,.40)
            for i in range(3):
                if dt>.3+i*.5:
                    x=.62;y=.72-i*.31
                    cube(x-.07,y-.015,.91,.081,.025,.018,'396e54',I,-.65)
                    cube(x+.04,y+.035,.91,.115,.025,.018,'396e54',I,.72)
        else:years(dt,kind=='one_fifth')
    elif kind=='sanction':
        camera(0,.3,7.5,t);cabinet()
        label('INDULTO_OCOR',-.77,.35,.83,.67,.62)
        label('INDULTO_SANC',.77,.35,1.00,.67,.62)
        # A separate official check, not converting any record to sanction automatically.
        cube(.75,-.63+.12*ease(dt),1.17,.19,.12,.08,'77937b')
    elif kind=='send':
        camera(0,.43,7.55,t);cabinet()
        person(t,-.6,-.03,-.85,'officer',ease(dt/1.1),0)
        folder(.55*ease(dt/2),-.18,1.04,dt,False)
    elif kind=='hearing':
        camera(0,.48,8.25,t);room_court()
        person(t,0,.85,-2.35,'judge',.12,0)
        cube(0,-.25,-1.63,1.10,.62,.27,'684f3b')
        cube(0,.38,-1.62,1.16,.045,.31,'ad8960')
        person(t,-1.18,-.16,-.45,'defense',.60, .63)
        person(t,1.18,-.16,-.45,'prosecution',.55,-.63)
        # Document resting on the bench; advocates turn to speak.
        p=transform(0,-.28,.34,0,0,-1.31)
        cube(0,0,0,.45,.40,.028,'e9e3d5',p)
        for j in range(3):cube(0,.22-j*.19,.045,.30,.022,.012,'899a8e',p)
    else:raise ValueError('unknown Indulto scene '+kind)
    return Image.frombytes('RGB',(W,H),fb.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

def other_home(t,dt,kind):
    fb.use();ctx.clear(.18,.20,.25,1,depth=1)
    camera(.08,.72,6.65-.12*ease(dt/2),t)
    # Another home, cool daylight outside and warm lamp; picture frames and sofa.
    cube(0,.3,-4,8,5,.1,'657678')
    cube(0,-2.25,-.2,8,.13,6,'927e6d')
    cube(-1.9,1.05,-3.7,1.17,1.12,.08,'3b4b58')
    cube(-1.9,1.05,-3.58,1.06,1.00,.03,'334c67')
    for v in (-2.45,-1.35):cube(v,1.05,-3.49,.045,1.0,.04,'bcc0aa')
    cube(-1.9,1.05,-3.48,1.05,.04,.04,'bcc0aa')
    ball(-2.18,1.59,-3.44,.18,.18,.025,'dad5ba')
    cube(1.75,1.31,-3.65,.45,.35,.04,'c3a981')
    cube(1.75,1.31,-3.59,.37,.27,.025,'687e7a')
    cube(.0,-1.22,-2.40,2.0,.46,.72,'455f62')
    cube(.0,-.88,-2.93,2.0,.72,.15,'57797a')
    for x in (-1.94,1.94):cube(x,-1.03,-2.4,.18,.32,.73,'3b5356')
    cube(2.35,-1.6,-2.4,.38,.38,.38,'5f594b')
    cube(2.35,-.66,-2.4,.035,.60,.035,'bca484')
    ball(2.35,.06,-2.4,.34,.26,.34,'d2ab72')
    # Two people face one another. Eye-line and arms move with the conversation,
    # not straight to the audience. They are not depicted as victims of this particular case.
    person(t,-.95,0,-.75,'relative',.28+.40*ease(dt),.42)
    person(t,.97,0,-.78,'victim_family',.25,-.44)
    cube(0,-1.23,.60,1.13,.10,.68,'6a5947')
    for x in (-.94,.94):cube(x,-1.78,.58,.055,.47,.055,'685246')
    # Phone stays on table rather than floating; both faces remain visible.
    p=transform(.02,-1.04,.70,-.02,0,-1.43)
    cube(0,0,0,.19,.32,.031,'263a42',p)
    cube(0,0,.035,.164,.28,.004,'8ca6ad',p)
    for j in range(3):cube(0,.15-j*.10,.04,.11,.019,.007,'e3e9df',p)
    return Image.frombytes('RGB',(W,H),fb.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

def paired(t,dt):
    a=original_scene(t,'mother',dt)
    b=other_home(t,dt,'other')
    # Full-width upper and lower panels, crop only excess ceiling and floor.
    cut=Image.new('RGB',(W,H),'#143b32')
    aa=a.crop((0,460,W,1420))
    bb=b.crop((0,420,W,1380))
    cut.paste(aa,(0,0));cut.paste(bb,(0,960))
    d=ImageDraw.Draw(cut);d.rectangle((0,954,W,966),fill='#fff4d9')
    return cut

def scene(t,kind,dt):
    if kind in ('two_homes','two_homes_final'):return paired(t,dt)
    if kind in ('other','other_return'):return other_home(t,dt,kind)
    return original_scene(t,kind,dt)

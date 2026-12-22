"""Tema Escala 5x2: nova direção audiovisual, sem reciclar personagens da edição anterior."""
from market import ctx,fb,program,transform,ball,cube,I,W,H
from math import sin,cos,pi
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import numpy as np

PAL = ["2a7d72","ebad67","3f6f82","aa6654","92b19b","d8c1a0"]
def B(x,y,z,w,h,d,col,p=I,a=0): ball(x,y,z,w,h,d,col,p,a)
def C(x,y,z,w,h,d,col,p=I,a=0): cube(x,y,z,w,h,d,col,p,a)
def clamp(x):return max(0.,min(1.,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)

# Four different adult silhouettes, not the generic round toy body.
def person(t,x,y,z,style=0,act='rest',scale=1.0,face=0):
    skin,hair,shirt,pants = [('a76848','392b2d','d09558','254f51'),('d5a182','493026','437b87','313f50'),
                             ('714332','211f27','56876c','283b45'),('c78868','4e3228','b25b47','374c63')][style]
    sway=.055*sin(t*3) if act in ('walk','reach') else .012*sin(t*2)
    p=transform(x,y+sway,z,0,face);p[:3,:3]*=scale
    # taller, smaller head; pants and jacket have separate proportions
    for side in (-1,1):
        stride=sin(t*4)*.35*side if act=='walk' else 0
        B(side*.24,-1.37,.16+stride,.23,.64,.24,pants,p,side*.05)
        B(side*.24,-1.91,.29+stride,.25,.14,.36,'213235',p)
    B(0,-.43,0,.66,.91,.37,shirt,p);B(0,-1.01,0,.53,.27,.34,shirt,p)
    C(0,-.14,.37,.43,.045,.01,'f5dcba',p)
    if style in (0,2):C(-.22,-.30,.39,.16,.18,.024,'294d4a',p)
    B(0,.31,.03,.21,.32,.22,skin,p)
    head=p@transform(0,.89,.02,.035*sin(t*2),.045*sin(t*2),-.055 if act=='reach' else 0)
    B(0,.03,-.04,.52,.67,.47,hair,head)
    B(0,-.045,.065,.47,.57,.47,skin,head)
    if style==0:
        B(-.02,.57,-.3,.26,.26,.25,hair,head);B(-.34,.04,-.06,.23,.43,.20,hair,head,.13)
    elif style==1:
        B(.12,.42,.26,.44,.17,.30,hair,head,-.18)
    elif style==2:
        for i in range(7):
            a=i*pi/6;B(.41*cos(a),.19+.31*sin(a),.04,.17,.17,.2,hair,head)
    else:
        B(0,.32,-.14,.48,.38,.37,hair,head);B(.4,-.14,-.18,.18,.52,.22,hair,head)
    for s in (-1,1):
        B(s*.44,-.03,-.01,.08,.115,.09,skin,head)
        blink=max(.08,min(1,abs((t+.35*style)%3.7-1.85)*12))
        B(s*.16,.035,.49,.074,.053*blink,.018,'fff4e0',head)
        B(s*.16+.014,-.005,.506,.034,.038*blink,.014,'273338',head)
        B(s*.16,.152,.483,.091,.022,.018,hair,head,s*(-.05 if act=='rest' else .08))
    B(0,-.104,.50,.065,.095,.065,skin,head)
    B(0,-.267,.468,.095,.023,.019,'72423b',head)
    for side in (-1,1):
        ang=side*.12; lift=(ease(t%3.4/.7)-ease((t%3.4-1.6)/.7)) if act in ('reach','pass') and side==1 else 0
        if act=='walk':ang=side*.18*sin(t*4)
        B(side*.57,-.37,.04,.18,.48,.19,shirt,p,ang)
        B(side*(.60+.14*lift),-.82+.50*lift,.13+.24*lift,.14,.40,.145,skin,p,-side*(.24+.61*lift))
        B(side*(.57+.33*lift),-1.08+.83*lift,.20+.29*lift,.13,.16,.13,skin,p)
    return p

def room(theme):
    walls={'factory':'426b62','home':'647c6c','shop':'466c79','union':'55726c','studio':'42685f'}
    C(0,1,-4.2,9,5,.10,walls[theme]);C(0,-2.25,0,8,.10,7,'8c9c82' if theme=='home' else '4a6e66')
    # wall geometry, skylight and distinct sets
    if theme=='factory':
        for i in range(5):
            x=-3+i*1.5; C(x,-.5,-3.7,.61,1.43,.19,'315952');C(x+.38,-.4,-3.48,.04,.21,.03,'c8b88b')
        C(2.7,.27,-1.1,.45,1.46,.35,'314b4c');C(2.7,1.0,-.72,.35,.40,.04,'e2bb70')
        C(2.7,1.0,-.67,.28,.25,.02,'234f55');C(2.7,.5,-.67,.20,.12,.02,'d9e1ac')
    if theme=='home':
        C(-1.4,-1.38,-1.6,1.68,.58,.78,'b48d70');C(-1.4,-.66,-2.22,1.55,.84,.18,'b48d70')
        C(1.9,.90,-3.9,1.32,1.08,.035,'ead6a7')
        for z in (-1,1):C(1.9+z*.66,.9,-3.84,.026,1.08,.03,'627c73')
        C(1.9,.9,-3.84,1.32,.03,.03,'627c73')
        C(2.7,-1.63,-1.4,.39,.65,.37,'b46e4d')
        for j in range(5):B(2.7+.22*sin(j),-.65+.32*cos(j),-1.4,.28,.5,.18,'3f8770',I,j*.44)
    if theme=='shop':
        C(0,-1.35,-.6,2.9,.55,.7,'b18a67');C(0,-.76,-.6,2.98,.07,.81,'eed2a4')
        for i in range(4):
            C(-2.7+i*1.8,.9,-3.8,.7,.56,.08,'d7c9a7')
            for j in range(3):C(-2.95+i*1.8+j*.26,.9,-3.65,.1,.31,.14,PAL[(i+j)%5])
    if theme=='union':
        C(0,-1.15,.2,2.4,.075,.71,'c6a47e');C(0,-1.74,.2,2.2,.50,.51,'618578')
        for j in range(3):C(-2.1+j*2.05,1.25,-4,.78,.61,.04,'d9cda7');C(-2.1+j*2.05,1.45,-3.92,.58,.07,.02,'688c7e')
    if theme=='studio':
        C(0,-1.9,-1.0,2.8,.15,1.3,'a9b59a');C(-2.6,.8,-3.5,.55,1.8,.04,'6f9789')
        C(2.6,.7,-3.5,.55,1.9,.04,'6f9789')

def phone(t,x,y,z,tilt=.1,s=1):
    p=transform(x,y,z,-.09+tilt*sin(t*1.5),-.05,.04);p[:3,:3]*=s
    C(0,0,0,.52,.94,.065,'213b3d',p)
    C(0,0,.075,.47,.86,.008,'cbe2d9',p)
    C(0,.68,.087,.40,.13,.006,'3c8174',p)
    C(0,-.76,.09,.14,.035,.009,'344d49',p)
    for i in range(5):C(-.12,.38-i*.21,.09,.27,.044,.008,'729c92',p)
    return p

def clock(t,x=0,y=0,z=.8):
    p=transform(x,y,z)
    B(0,0,0,1.05,1.05,.13,'d6b47d',p);B(0,0,.12,.94,.94,.045,'f3edd8',p)
    for i in range(12):
        a=i*pi/6; C(.78*sin(a),.78*cos(a),.19,.033,.09,.018,'45635d',p,-a)
    for a,l,col in ((-.75+.08*t,.41,'2c584c'),(.45+1.4*t,.74,'c27b4c')):
        C(-sin(a)*l*.44,cos(a)*l*.44,.22,.029,l*.55,.02,col,p,a)
    B(0,0,.26,.075,.075,.03,'c27b4c',p)

def envelope(t,x,y,z,clr='f4e1ba'):
    p=transform(x,y,z,-.08*sin(t),.1*sin(t*.5))
    C(0,0,0,.75,.51,.045,clr,p);C(0,.22,.06,.68,.035,.009,'487367',p)
    for i in range(4):C(-.10,.10-i*.13,.06,.49-.06*i,.018,.008,'92a695',p)
    return p

def board(t,n=7,x=0,y=.1,z=.35):
    p=transform(x,y,z,-.025,.05*sin(t*.55),-.035)
    C(0,0,0,1.9,.72,.06,'efdfb8',p);C(0,.46,.07,1.78,.20,.01,'2f7566',p)
    for i in range(n):C(-1.53+i*.51,-.22,.10,.21,.34,.03,'cfb075' if i in (2,6) else '589080',p)
    return p

fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
@lru_cache(None)
def F(s):return ImageFont.truetype(fontpath,s)
def tx(d,xy,label,size=36,color='#fdf4df',anchor='mm'):d.text(xy,label,font=F(size),fill=color,anchor=anchor)
def rounded(d,b,fill,rad=28,outline=None,width=1):d.rounded_rectangle(b,rad,fill,outline,width)
def bar(d,x,y,w,h,frac,color='#d4ab67'):
    rounded(d,(x,y,x+w,y+h),'#41675f',h//2)
    if frac>0:rounded(d,(x,y,x+max(h,w*clamp(frac)),y+h),color,h//2)
def week(d,y,off,progress=1,label=None):
    x0=116
    if label:tx(d,(540,y-34),label,32,'#d3e7d2')
    for i,n in enumerate(['SEG','TER','QUA','QUI','SEX','SÁB','DOM']):
        x=x0+i*121
        fill='#ddba78' if i in off else '#4b8678'
        if i==max(off) and progress<.8:fill='#4b8678' if progress<.45 else '#ddba78'
        rounded(d,(x,y,x+106,y+133),fill,18)
        tx(d,(x+53,y+32),n,30,'#143b34')
        tx(d,(x+53,y+88),'F' if i in off else 'T',45,'#173a32')
def graphic(im,kind,dt):
    d=ImageDraw.Draw(im,'RGBA')
    # Reserve the upper and lower Instagram UI/caption regions. Clear, readable
    # semantic overlays only, not a full screen presentation.
    y=1150;p=ease(dt/.55)
    def back(h=230):
        rounded(d,(100,y-30,980,y+h),'#133d38',36)
    if kind=='opening':back(228);week(d,y+12,{6},1,'A ESCALA ANTIGA');tx(d,(540,y+184),'T = trabalho    F = folga',29,'#e3d9b5')
    elif kind=='right':back(280);week(d,y+30,{2,6},p,'SEGUNDA FOLGA');tx(d,(540,y+210),'T = trabalho    F = folga',29,'#e2c784')
    elif kind=='date':back(200);tx(d,(540,y+68),'16 DE DEZEMBRO',54,'#f5d391');tx(d,(540,y+140),'A REGRA GERAL MUDOU',29)
    elif kind=='rest':back(180);tx(d,(290,y+60),'24 h',64,'#f2d491');tx(d,(790,y+60),'24 h',64,'#f2d491');tx(d,(540,y+95),'+',40);tx(d,(540,y+150),'Dois descansos na semana',30)
    elif kind=='hours':back(190);tx(d,(540,y+40),'42 HORAS',64,'#f5d391');bar(d,175,y+106,730,26,p);tx(d,(540,y+159),'Teto semanal',28)
    elif kind=='pay':back(180);tx(d,(290,y+45),'ANTES',27);tx(d,(790,y+45),'DEPOIS',27);tx(d,(540,y+100),'=',72,'#f5d391');tx(d,(290,y+108),'SALÁRIO',33);tx(d,(790,y+108),'SALÁRIO',33)
    elif kind=='limit':back(178);tx(d,(540,y+50),'O DIREITO É AO DESCANSO',38,'#f5d391');tx(d,(540,y+112),'Não a um dia fixo.',31)
    elif kind=='weekend':back(225);week(d,y+7,{1,6},1,'Exemplo: sábado de trabalho');tx(d,(540,y+180),'T = trabalho    F = folga',29,'#e3d9b5')
    elif kind=='split':back(245);week(d,y+5,{2,6},1,'Exemplo: folgas separadas');tx(d,(540,y+185),'Domingo é preferencial',28,'#f0d69a')
    elif kind=='clock':back(180);tx(d,(540,y+55),'8 h 24 min',73,'#f4d48c');tx(d,(540,y+135),'Na transição, se aplicável',29)
    elif kind=='five':back(240)
    elif kind=='agreement':back(178);tx(d,(540,y+50),'ACORDO COLETIVO?',45,'#f4d48c');tx(d,(540,y+115),'A distribuição pode mudar.',31)
    elif kind=='checkrest':back(195);tx(d,(540,y+38),'1 / DUAS FOLGAS',40,'#f4d48c');week(d,y+72,{2,6},1)
    elif kind=='checkhours':back(180);tx(d,(540,y+40),'2 / SOMA DA SEMANA',39,'#f4d48c');tx(d,(540,y+110),'Até 42 h',56)
    elif kind=='checkpay':back(180);tx(d,(540,y+40),'3 / HOLERITE',44,'#f4d48c');tx(d,(540,y+110),'Salário sem corte',43)
    elif kind=='old':back(230);week(d,y+10,{6},1,'Se ainda estiver assim…');tx(d,(540,y+180),'T = trabalho    F = folga',29,'#e3d9b5')
    elif kind=='union':back(180);tx(d,(540,y+45),'GUARDE A ESCALA',46,'#f4d48c');tx(d,(540,y+112),'Procure seu sindicato.',31)
    elif kind=='final':back(228);week(d,y+10,{2,6},1,'E NA SUA ESCALA?');tx(d,(540,y+191),'Onde caiu a segunda folga?',31,'#f4d48c')
    if kind=='five':
        for i in range(5):
            x=153+i*160;h=132*ease((dt-i*.15)/.65)
            rounded(d,(x,y+165-h,x+112,y+165),'#63a090',19)
            tx(d,(x+56,y+193),str(i+1),27)
        tx(d,(540,y+5),'5 dias = 42 h',36,'#f2d491')
    return im

def scene(t,kind,dt):
    ctx.clear(.095,.19,.18,1,depth=1)
    theme=('factory' if kind in ('opening','old','hours') else 'home' if kind=='rest' else 'shop' if kind in ('limit','weekend','pay') else 'union' if kind in ('agreement','union','checkpay') else 'studio')
    pan=.20*sin(t*.7); y=.50;dist=8.0-.25*ease(dt/.8)
    if kind in ('right','split','date','clock','five','checkrest','checkhours'):y=.38;dist=7.3-.16*ease(dt/.6)
    if kind=='opening':y=.68;dist=6.75-.25*ease(dt/2)
    if kind in ('pay','agreement','union'):y=.58;dist=7.22-.20*ease(dt/.9)
    if kind in ('limit','old'):y=.72;dist=7.0
    if kind=='final':y=.23;dist=6.6
    f=2.06;vp=np.array([[f*16/9,0,0,0],[0,f,0,0],[0,0,-1.002,-.2002],[0,0,-1,0]],dtype='f4')
    program['vp'].write((vp@transform(-pan,-y,-dist)).T.tobytes())
    room(theme)
    if kind=='opening':
        person(t,-.45,-.02,.3,0,'reach',1,-.10);phone(t,.72-.26*ease(dt/1.4),-.25+.28*ease(dt/1.4),1.12,.14,.88)
    elif kind=='old':
        person(t,-.92,-.04,.3,2,'reach',1,-.17);person(t,1.19,-.08,-.3,1,'walk',.87,.15);board(t,7,.65,.38,.95)
    elif kind=='right':
        phone(t,-1.0,-.05,.58,.15,1.12);board(t,7,.64,.42,.3)
        C(.58,.07,1.3,.17,.21,.12,'eac47f',I,.18*sin(dt*3))
    elif kind=='date':
        for j in range(3):
            p=transform(-.85+j*.67,.06,-.1+j*.25,.09*sin(dt),.12)
            C(0,0,0,.73,.93,.05,'efdfba',p);C(0,.66,.06,.67,.19,.02,'3b7e71',p)
        C(0,-.18,1.05,1.05,.59,.07,'d9a65f',I,.06*sin(t))
    elif kind=='rest':
        person(t,-1.18,-.20,.4,0,'rest',.88,-.15);person(t,1.17,-.13,-.15,3,'rest',.88,.15)
        C(0,-1.06,.56,.76,.06,.54,'d6b484');C(-.23,-.83,.64,.15,.18,.13,'f2e6d0');C(.31,-.83,.35,.15,.18,.13,'c5d9c7')
    elif kind=='hours':
        person(t,-1.15,-.04,0,2,'walk',.9,-.12);clock(t,.75,.42,.9)
    elif kind=='pay':
        person(t,-1.14,-.10,-.05,1,'pass',.84,-.1);person(t,1.14,-.10,-.05,3,'reach',.84,.1)
        envelope(t,.11+.45*ease(dt/.8),-.30,.98)
    elif kind=='limit':
        person(t,-.94,-.04,-.03,3,'reach',.97,-.05);phone(t,.98,.15,.75,.07,.96)
    elif kind=='weekend':
        person(t,-1.20,-.05,-.03,2,'reach',.9,-.1);person(t,1.31,-.03,-.33,1,'walk',.88,.16)
        board(t,7,.10,.4,1.1)
    elif kind=='split':
        board(t,7,0,.25,.58);C(-1.0,-.5,1.1,.33,.29,.08,'e2b879',I,.25*sin(t));C(1.0,-.5,1.1,.33,.29,.08,'e2b879',I,-.25*sin(t))
    elif kind=='clock':
        clock(t,0,.13,.76);C(-1.3,-.66,.55,.37,.28,.20,'d39c63');C(1.22,-.65,.55,.25,.29,.16,'4d8982')
    elif kind=='five':
        for j in range(5):
            h=.8*ease((dt-j*.16)/.65)
            C(-1.6+j*.79,-.75+h/2,.7,.27,max(.04,h/2),.22,PAL[j%len(PAL)])
        clock(t,0,1.0,-.6)
    elif kind=='agreement':
        person(t,-1.35,-.08,-.12,0,'reach',.84,-.05);person(t,1.35,-.08,-.12,2,'pass',.84,.05)
        envelope(t,0,-.79,.96);C(.55,-.65,.96,.04,.38,.04,'36525b',I,-.39+.1*sin(dt))
    elif kind=='checkrest':board(t,7,0,.29,.69)
    elif kind=='checkhours':clock(t,0,.2,.95)
    elif kind=='checkpay':
        envelope(t,-.85,.04,.7);envelope(t,.85,.04,.7,'e5ce9e')
    elif kind=='union':
        person(t,-1.19,-.10,.04,0,'pass',.86,-.14);person(t,1.21,-.07,-.1,3,'reach',.88,.18)
        phone(t,-.16+.36*ease(dt/.7),-.55,1.14,.07,.78)
    elif kind=='final':phone(t,0,.15,.9,.09,1.48)
    im=Image.frombytes('RGB',(W,H),fb.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return graphic(im,kind,dt)

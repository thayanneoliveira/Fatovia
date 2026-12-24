"""Conanda: sober hospital and documentary narrative. No minors or reenactment.
All scenes are stylized 3D, with generic institutional props, no real patients or records.
Shared EGL renderer uses 4x MSAA at 1080x1920.
"""
from math import sin,cos,pi
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import market
from market import ctx,fb,program,transform,cube,ball,I,W,H

def ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)

def camera(t,x,y,z):
    f=2.25
    vp=np.array([[f*16/9,0,0,0],[0,f,0,0],[0,0,-1.002,-.2002],[0,0,-1,0]],dtype='f4')
    program['vp'].write((vp@transform(-x,-y,-z)).T.tobytes())

@lru_cache(None)
def texture(key):
    labels={
      'C_PROTO':'ORIENTAÇÃO','C_LEI':'LEI PENAL',
      'C_FLUXO':'FLUXO ESCRITO','C_CONS':'CONSELHO',
      'C_SIGILO':'SIGILO','C_DOC':'ATENDIMENTO',
    }
    im=Image.new('RGB',(820,500),'#e9eee6')
    d=ImageDraw.Draw(im); f='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    d.rectangle((0,0,820,130),fill='#335e54')
    d.text((410,65),labels[key],font=ImageFont.truetype(f,48),anchor='mm',fill='#fff9e8')
    for j in range(4):
        y=190+j*66
        d.rounded_rectangle((65,y,754-90*(j%2),y+19),9,fill='#a4b2aa')
    tex=ctx.texture(im.size,3,im.tobytes());tex.build_mipmaps()
    return tex
oldpaper=market.paper
market.paper=lambda key:texture(key) if key.startswith('C_') else oldpaper(key)

def folder(x,y,z,color='7d9689',label=None,roll=0,tilt=0):
    p=transform(x,y,z,roll,0,tilt)
    cube(0,0,0,.88,.65,.065,color,p)
    cube(-.13,.69,0,.41,.09,.065,color,p)
    cube(0,0,.075,.76,.54,.025,'eff1e9',p,0,label)
    return p

def adult_hands(p,t,spread=0.):
    # Cropped close-up: adult forearms in long sleeves, no faces or patients.
    for side,skin,sleeve in [(-1,'996d52','4c7776'),(1,'b18567','d5d9d1')]:
        x=side*(.77+spread)
        arm=p@transform(x,-.75,.16,side*.11)
        cube(0,-1.10,-.02,.175,1.01,.11,sleeve,arm,-side*.03)
        ball(0,-.17,.09,.15,.27,.13,skin,arm)
        for j in range(4):
            ball((j-1.5)*.057,.015+.018*sin(t+j),.145,.038,.14-.012*(j%2),.038,skin,arm)
        ball(-side*.125,-.04,.15,.06,.12,.07,skin,arm,side*.30)

def chair(x,y,z,angle=0,shade='597c75'):
    p=transform(x,y,z,0,angle)
    cube(0,0,0,.48,.09,.45,shade,p)
    cube(0,.52,-.4,.48,.50,.10,shade,p)
    for xx in (-.38,.38):
        for zz in (-.32,.32):
            cube(xx,-.47,zz,.05,.46,.05,'53656a',p)

def hall(t,opened=0.,divider=True):
    cube(0,-1.65,-2.5,3.2,.08,8,'b6c4c4')
    cube(0,2.3,-2.8,3.2,.055,8,'d1dad7')
    for side in (-1,1):
        cube(side*2.5,.32,-2.9,.10,2.0,8,'d8e4e0')
        cube(side*2.38,-.61,-2.9,.046,.075,8,'6d9891')
        for z in (-.5,-3,-6):
            cube(side*2.36,.1,z,.048,1.36,.92,'728a88')
            cube(side*2.30,.98,z,.028,.24,.76,'b0d1ca')
            cube(side*2.26,-.15,z+.58,.06,.04,.06,'536a64')
    for z in (1,-1.8,-4.6,-7.2):
        cube(0,2.2,z,1.00,.04,.15,'f8fff9')
        cube(0,-1.55,z,3.0,.014,.012,'a7b8b6')
    cube(0,.31,-9.2,2.5,1.95,.08,'829f9c')
    cube(0,1.9,-8.9,1.0,.08,.08,'f5f3d9')
    for side in (-1,1):
        cube(side*.99,.15,-8.94,.06,1.62,.08,'5c7b77')
        cube(side*1.65,-1.15,-5.20,.27,.40,.25,'708e87')
        cube(side*1.65,-.70,-5.20,.16,.08,.18,'a0bbb0')
    cube(0,.15,-9.1,.92,1.54,.045,'eef2e2')
    if divider:
        p=transform(-.95,.15,-8.96,0,opened*1.5)
        cube(.91,0,0,.91,1.53,.06,'a7bcba',p)
        cube(1.66,-.13,.08,.10,.06,.055,'d6e0d9',p)

def office(wall='aebfba',desk='a5b5b1'):
    cube(0,.4,-4.2,6,4,.1,wall)
    cube(0,-1.68,-.5,6,.10,5,'819996')
    cube(0,-.61,0,1.8,.10,.83,desk)
    for x in (-1.56,1.56):cube(x,-1.14,0,.075,.53,.7,'566d6b')
    cube(-1.85,.72,-3.9,.86,.65,.06,'e1e9e6')
    cube(-1.85,.72,-3.79,.76,.55,.01,'b8d8d3')
    for i in range(3):
        cube(1.62,-.46+i*.64,-3.55,.68,.26,.3,'6d8580')
        cube(1.62,-.45+i*.64,-3.21,.16,.054,.025,'c9d7d1')

def records_room():
    cube(0,.3,-4.2,6,4,.1,'909f9b')
    cube(0,-1.68,0,6,.08,5,'a1ada9')
    for x in (-1.55,0,1.55):
        cube(x,.25,-2.4,.70,1.65,.46,'647e79')
        for j in range(4):
            yy=1.4-j*.76
            cube(x,yy,-1.90,.61,.31,.035,'a4b4ac')
            cube(x,yy-.04,-1.85,.18,.04,.045,'4b6865')
    cube(0,-.7,.6,1.55,.10,.63,'bebdb1')
    for x in (-1.2,1.2):cube(x,-1.25,.6,.07,.49,.45,'718681')

def deliberation():
    cube(0,.45,-4.2,6,4,.10,'a39f90')
    cube(0,-1.68,0,6,.09,5,'b5ad9c')
    for x in (-2,-1,0,1,2):
        cube(x,.40,-3.8,.05,2.5,.10,'bdb29c')
    cube(0,-.15,-2.05,2.05,.56,.64,'6d675a')
    cube(0,.42,-2.05,2.12,.07,.70,'ccb59a')
    for x in (-1.24,0,1.24):
        chair(x,.90,-2.48,0,'696f68')
    cube(0,-.52,.65,1.3,.08,.63,'a4947e')
    for x in (-1.10,1.10):cube(x,-1.11,.65,.07,.51,.45,'746e62')

def clock(x,y,z,t):
    ball(x,y,z,.28,.28,.05,'4b6864')
    ball(x,y,z+.06,.245,.245,.028,'e6ebe0')
    for i in range(12):
        a=i*pi/6
        cube(x+.196*sin(a),y+.196*cos(a),z+.096,.014,.035,.012,'60756d',I,-a)
    a=t*.65
    cube(x+.07*sin(a),y+.07*cos(a),z+.11,.018,.074,.012,'48635d',I,-a)
    a=.6
    cube(x+.045*sin(a),y+.045*cos(a),z+.12,.021,.05,.012,'48635d',I,-a)

def pathway(t,broken=False):
    # Three actual desks/folders along a route; no invented procedural sequence.
    for j,x in enumerate((-1.02,0,1.02)):
        p=transform(x,-.34,.13)
        cube(0,0,0,.42,.13,.45,'738d87',p)
        cube(0,.17,0,.35,.045,.37,'d0ddd4',p)
        if broken and j==1:
            cube(0,.45,0,.44,.28,.04,'aa8d68',p)
    for j in range(2):
        if broken and j==1:continue
        cube(-.52+j*1.04,-.1,.15,.12,.035,.04,'c5dfc3')
    progress=ease(t/2.1)
    x=-1.02+2.04*progress if not broken else -.95+.83*progress
    ball(x,.17,.18,.12,.12,.12,'e6c48a')

def book(x,y,z,cover='3e6660',title=None):
    p=transform(x,y,z,0,0,-.1)
    cube(0,0,0,.68,.82,.18,cover,p)
    cube(.08,0,.17,.60,.75,.06,'e8dec6',p)
    cube(0,0,.25,.65,.80,.04,cover,p,0,title)
    return p

def scene(t,kind,dt):
    fb.use();ctx.clear(.17,.24,.25,1,depth=1)
    q=ease(dt/2.1)
    if kind=='corridor':
        camera(t,0,.14,7.7-.48*q);hall(t,.33*q)
    elif kind=='reception':
        camera(t,.05,.45,6.6-.15*q);office()
        # Reception counter, monitor and handoff, with a real physical surface.
        cube(0,-.91,.72,1.67,.41,.10,'7f9b96')
        cube(0,-.46,.70,1.80,.052,.18,'d0ded6')
        p=folder(-.23,-.05+.11*q,1.0,'6e9285',None,-.045+.04*q)
        adult_hands(p,t)
        cube(1.05,.38,-.08,.38,.30,.07,'455b5c')
        cube(1.05,.38,.006,.33,.25,.015,'b3d5cb')
        cube(1.05,.01,-.04,.055,.13,.045,'526d65')
        cube(1.05,-.13,-.04,.18,.03,.15,'697f76')
    elif kind=='protocol':
        camera(t,0,.56,5.4-.28*q);office()
        p=folder(-.28+.28*q,.52,.58,'6a8e7f','C_PROTO',.06-.06*q)
        adult_hands(p,t)
        folder(.80,-.42,.25,'9caa9e',None,tilt=-.9)
    elif kind=='privacy':
        camera(t,-.14,.02,6.15);office('a9beb7','99aaa2')
        chair(-.78,-.70,.7,.22);chair(.92,-.70,.7,-.25)
        p=transform(0,.5,-1.42,0,1.10*(1-q))
        cube(.9,0,0,.9,1.35,.065,'789995',p)
        cube(1.66,-.1,.09,.08,.045,.07,'dfdfca',p)
        folder(0,-.24,.1,'6a9486','C_SIGILO',tilt=-.70)
    elif kind=='removed':
        camera(t,0,.55,5.00);office()
        folder(-.48-1.05*q,.40-.42*q,.68,'82988c','C_PROTO',.12*q)
        book(.68,.35,.36,'4e6d65','C_LEI')
    elif kind=='law':
        camera(t,-.10,.43,5.30-.15*q);office('a3aea8','a3a3a1')
        book(0,.32,.62,'426a60','C_LEI')
        for i in range(3):
            cube(-1.15,-.30+i*.17,.03,.38,.07,.27,'8b9a8a')
        # A closed statute remains in the same position as the previous scene.
    elif kind=='archive':
        camera(t,-.12,.30,6.55-.18*q);records_room()
        # A folder is returned to the records drawer; no real patient details.
        cube(0,.64,-1.32,.57,.25,.54,'b6c4bb')
        p=folder(-.05,.36-.14*q,.71-1.15*q,'708f83',None,tilt=-.64)
        adult_hands(p,t)
    elif kind=='court':
        camera(t,0,.28,7.25-.22*q);deliberation()
        # Empty institutional chamber and a single text; no logo or named court.
        book(.08,-.14+.04*q,.79,'3d6d61','C_LEI')
    elif kind=='removed_flow':
        camera(t,0,.35,6.15);office();pathway(dt,False)
        folder(0,1.16-.15*q,-.08,'839a90','C_FLUXO')
    elif kind=='council':
        camera(t,.03,.45,6.8);deliberation()
        folder(-.56+.28*q,.08,.85,'73948b','C_CONS',-.045)
        book(.62,.11,.84,'42655d','C_LEI')
        # Compare a council orientation and law, no invented real votes.
    elif kind=='local_barrier':
        camera(t,0,.24,6.15);office('adbbb9','93a9a4');pathway(dt,True)
        folder(.83,.50,.24,'869a87')
    elif kind=='waiting':
        camera(t,.0,.12,6.3-.22*q);hall(t,.1)
        clock(0,1.78,-8.85,t)
        for j in range(2):
            chair(-1.05,-.94,.0-j*1.1,pi/2,'75958d')
        # Empty waiting chairs only. No person, no dramatic reenactment.
    elif kind=='written':
        camera(t,-.02,.45,6.0);office()
        p=folder(.0,.34+.09*q,.67,'6e9485','C_FLUXO',.02)
        adult_hands(p,t)
    elif kind=='door':
        camera(t,0,.06,5.8-.36*q);hall(t,.25+.75*q)
    else:raise ValueError(f'Unknown scene {kind}')
    return Image.frombytes('RGB',(W,H),fb.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

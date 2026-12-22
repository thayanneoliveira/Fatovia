"""Procedural 3D workplace: a weekly roster, clock, pay document and worker.
Uses the existing renderer's mesh, camera and lighting; never its market scenes.
"""
from market import ctx,fb,program,transform,ball,cube,skin,hair,dark,cream,I,W,H
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import market
from math import sin,cos,pi
import numpy as np

def workplace():
 cube(0,0,-4.1,8,5,.12,'426c65')
 cube(0,-2.3,-.3,7,.13,6,'69958c')
 # lockers and bench, not an institutional title card
 for i in range(6):
  x=-3.3+i*1.28
  cube(x,-.10,-3.13,.59,1.76,.45,'184d48')
  for k in range(4):cube(x,1.05+k*.085,-2.66,.29,.024,.02,'739991')
  cube(x+.36,-.15,-2.61,.05,.26,.035,'d2b47d')
 cube(0,-1.65,-.9,2.85,.12,.64,'ba895c')
 for x in (-2.25,2.25):cube(x,-2.03,-.9,.095,.3,.35,'263b3a')
 cube(0,3.05,-2.5,3,.045,.28,'f7e4b1')

def worker(t,relief=False):
 parent=transform(-.13,-.19,.2,0,.095*sin(t))
 for side in (-1,1):
  ball(side*.32,-1.57,.02,.29,.75,.32,'263d47',parent)
  ball(side*.32,-2.12,.19,.30,.17,.42,'202f35',parent)
 ball(0,-.66,0,.91,1.20,.51,'427a83',parent)
 cube(.0,-.40,.48,.35,.19,.07,'294853',parent)
 face=parent@transform(0,1.13,.08,0,-.10+.07*sin(t),.08+.05*cos(t*2))
 ball(0,.05,-.12,.80,.92,.76,hair,face)
 ball(0,-.05,.04,.72,.82,.70,skin,face)
 for s in [-1,1]:
  ball(s*.69,-.06,-.02,.12,.18,.12,skin,face)
  ball(s*.27,.025,.69,.12,.087,.043,'f6eed9',face)
  ball(s*.27,-.013,.731,.065,.059,.027,dark,face)
  ball(s*.27,.206,.68,.15,.037,.035,hair,face,s*(.05 if relief else -.18))
 ball(0,-.15,.72,.094,.107,.092,'a96044',face)
 for i in range(-5,6):
  ball(i*.028,-.38+(.05 if relief else -.032)*(i/5)**2,.68,.028,.017,.026,'704332',face)
 ball(0,.565,.43,.61,.27,.30,hair,face)
 for s in [-1,1]:
  ball(s*.79,-.50,.18,.26,.66,.29,'427a83',parent,s*.22)
  ball(s*.60,-.80,.51,.21,.49,.22,skin,parent,-s*.48)
  ball(s*.42,-.60,.94,.18,.21,.16,skin,parent)
 return parent

@lru_cache(None)
def roster_texture(label):
 im=Image.new('RGB',(1000,570),'#f5ead1')
 d=ImageDraw.Draw(im)
 F='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
 font=lambda n:ImageFont.truetype(F,n)
 days=set(map(int,label.removeprefix('ROSTER_')))
 d.rectangle((0,0,1000,104),fill='#245c54')
 d.text((500,52),'ESCALA DA SEMANA',font=font(48),anchor='mm',fill='#fff8e7')
 for i,n in enumerate(('SEG','TER','QUA','QUI','SEX','SÁB','DOM')):
  x=30+i*136
  d.text((x+62,160),n,font=font(28),anchor='mm',fill='#244d44')
  color='#438d79' if i in days else '#edc76e'
  d.rounded_rectangle((x,195,x+124,436),radius=14,fill=color)
  d.text((x+62,312),'T' if i in days else 'F',font=font(48),anchor='mm',fill='#193d35')
 d.text((500,510),'T = TRABALHO     F = FOLGA',font=font(32),anchor='mm',fill='#244d44')
 tex=ctx.texture(im.size,3,im.tobytes());tex.build_mipmaps()
 return tex
oldpaper=market.paper
market.paper=lambda label:roster_texture(label) if label.startswith('ROSTER_') else oldpaper(label)
def roster(t,days,center,scale=1):
 p=transform(*center,-.015,.07*sin(t),-.03)
 cube(0,0,0,1.53*scale,.87*scale,.065*scale,'e6d5aa',p,0,'ROSTER_'+''.join(map(str,sorted(days))))
 return p
def clock(t):
 p=transform(0,.26,1.2)
 ball(0,0,0,1.16,1.16,.13,'e8d7af',p)
 ball(0,0,.12,1.02,1.02,.045,'f6f1df',p)
 for i in range(12):
  a=i*pi/6
  cube(.86*sin(a),.86*cos(a),.17,.035,.11,.017,'284d44',p,-a)
 for a,l,clr in ((-1.1+.12*sin(t),.52,'244c43'),(.10+1.9*t,.78,'2f786d')):
  cube(-sin(a)*l*.46,cos(a)*l*.46,.2,.033,l*.52,.016,clr,p,a)
 ball(0,0,.24,.073,.073,.04,'d6a852',p)

def pay(t):
 p=transform(0,.12,1.1,.045*sin(t),.10*sin(t*.8))
 for i in range(2):
  q=p@transform((i-.5)*1.3,0,0)
  cube(0,0,0,.58,1.06,.04,'fff1d8',q)
  cube(0,.72,.05,.47,.12,.014,'2a6d5d',q)
  for j in range(4):
   cube(-.06,.42-j*.21,.05,.39,.035,.013,'8b9d86',q)
  cube(0,-.67,.05,.45,.145,.012,'c4d98f',q)
def scene(t,kind,dt):
 ctx.clear(.12,.27,.23,1,depth=1)
 x=.04*sin(t);y=.44;dist=7.85-.12*min(dt,3)
 if kind in ('face','relief'):y=.92;dist=5.9-.07*min(dt,3)
 if kind in ('old','new','split','check'):y=.28;dist=8.4-.075*min(dt,3)
 if kind in ('clock','pay'):y=.28;dist=7.15-.08*min(dt,3)
 f=2.05
 vp=np.array([[f*16/9,0,0,0],[0,f,0,0],[0,0,-1.002,-.2002],[0,0,-1,0]],dtype='f4')
 program['vp'].write((vp@transform(-x,-y,-dist)).T.tobytes())
 workplace()
 if kind=='clock':clock(t)
 elif kind=='pay':pay(t)
 elif kind in ('old','new','split','check'):
  days=set(range(6)) if kind=='old' else {0,1,3,4,5} if kind=='split' else set(range(5))
  roster(t,days,(0,.3,1.1))
 else:
  worker(t,kind=="relief")
  roster(t,set(range(6)) if kind=='opening' else {0,1,3,4,5},(-.02,-.66,1.34),.47)
 return Image.frombytes('RGB',(W,H),fb.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

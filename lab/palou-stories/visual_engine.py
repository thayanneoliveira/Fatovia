from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import math,random
W,H=1080,1920;S=2
INK='#163a32'; GREEN='#0b493b'; CREAM='#f7f1de'; LIGHT='#d7eac4'; OCHRE='#dba657'; RUST='#b9684f'; TEAL='#3f8174'; NAVY='#344e53'; MID='#a8bfb0'; MUTED='#8a9f92'; GRAY='#d5d4c7'; RED='#b95243'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans';
@lru_cache(None)
def font(size,bold=True):return ImageFont.truetype(FONT+('-Bold' if bold else '')+'.ttf',round(size*S))
def lerp(a,b,t):return a+(b-a)*t
def ease(t):t=max(0,min(1,t));return t*t*(3-2*t)
def q(v):return int(round(v*S))
class Draw:
 def __init__(self,bg):self.im=Image.new('RGB',(W,H),bg);self.d=ImageDraw.Draw(self.im)
 def xy(self,p):return tuple(q(x) for x in p)
 def box(self,b,fill,outline=None,w=1,r=0):
  if r:self.d.rounded_rectangle(self.xy(b),q(r),fill=fill,outline=outline,width=q(w))
  else:self.d.rectangle(self.xy(b),fill=fill,outline=outline,width=q(w))
 def el(self,b,fill,outline=None,w=1):self.d.ellipse(self.xy(b),fill=fill,outline=outline,width=q(w))
 def line(self,pts,fill,w=2):self.d.line([self.xy(p) for p in pts],fill=fill,width=q(w),joint='curve')
 def poly(self,pts,fill,outline=None,w=1):self.d.polygon([self.xy(p) for p in pts],fill=fill);self.line(pts+[pts[0]],outline,w) if outline else None
 def txt(self,x,y,t,size,fill=INK,bold=True,anchor='mm'):self.d.text(self.xy((x,y)),t,font=font(size,bold),fill=fill,anchor=anchor)
 def arc(self,b,start,end,fill,w=2):self.d.arc(self.xy(b),start,end,fill=fill,width=q(w))
 def joint(self,a,b,color,width):self.line([a,b],color,width);r=width/2;self.el((a[0]-r,a[1]-r,a[0]+r,a[1]+r),color);self.el((b[0]-r,b[1]-r,b[0]+r,b[1]+r),color)
# Consistent cast across every scene; code-native illustration, not a copy of Palou.
CAST={'father':('#9b6245','#302a26',TEAL,'#334e50','short'),'mother':('#c58c69','#55342f',RUST,'#74544d','bun'),'boss':('#80543f','#302d2c','#597184','#3a4445','bob')}
def person(d,role,x,y,s,t,pose='wait',face=1,emotion='concerned',hand_target=None):
 skin,hair,shirt,pants,style=CAST[role];p=lambda a,b:(x+a*s,y+b*s);r=lambda a,b,c,e:(x+a*s,y+b*s,x+c*s,y+e*s)
 # head y, feet y+265; body and limbs drawn with rounded ends and grounded feet
 swing=math.sin(t*5)*12 if pose=='walk' else 0;bob=abs(math.sin(t*5))*2 if pose=='walk' else 0
 d.el(r(-47,255,47,270),'#b7b9a9')
 for side in (-1,1):
  hip=p(side*19,155);knee=p(side*22,207);foot=p(side*24+(swing*side),252)
  d.joint(hip,knee,pants,26*s);d.joint(knee,foot,pants,23*s)
  d.box((foot[0]-15*s,foot[1]-6*s,foot[0]+20*s,foot[1]+12*s),'#253b39',r=6*s)
 d.box(r(-44,69,44,169),shirt,INK,1.1,r=21*s)
 d.line([p(-23,82),p(-27,145)],'#ffffff' if role=='boss' else '#78a694' if role=='father' else '#dca48e',1.4*s)
 d.box(r(-13,52,13,82),skin,r=5*s)
 # ears, hair silhouette, face (directional eyes, asymmetrical posture)
 d.el(r(-38,-12,38,65),hair,INK,1);d.el(r(-33,0,33,65),skin,INK,1)
 d.el(r(-38,23,-26,39),skin);d.el(r(26,23,38,39),skin)
 if style=='short':
  d.poly([p(-34,7),p(-27,-9),p(-5,-16),p(22,-11),p(34,4),p(29,17),p(17,8),p(-12,9),p(-30,17)],hair)
 elif style=='bun':
  d.el(r(15,-25,43,4),hair,INK,1);d.arc(r(-36,-9,36,55),178,360,hair,9*s)
 else:d.box(r(-39,0,-27,61),hair,r=4*s);d.box(r(27,0,39,61),hair,r=4*s)
 blink=abs((t+0.3)%4.1-1.9)<.06
 for ex in (-12,12):
  d.el(r(ex-6,25,ex+6,31 if not blink else 27),CREAM,INK,.7);d.el(r(ex+face*2-2,25,ex+face*2+3,30),INK)
  d.line([p(ex-7,20+(-2 if emotion=='concerned' and ex<0 else 0)),p(ex+6,19+(2 if emotion=='concerned' and ex>0 else 0))],hair,1.9*s)
 d.line([p(face*3,34),p(face*5,39),p(face*1,40)],'#784a35',1.1*s)
 if emotion=='calm':d.arc(r(-7,42,9,54),5,170,'#693831',1.8*s)
 else:d.arc(r(-8,46,8,57),200,340,'#693831',1.7*s)
 # arms articulated; interaction uses exact hand target on prop. Left hand supports if carrying.
 for side in (-1,1):
  shoulder=p(side*37,86);elbow=p(side*51,123);hand=p(side*45+swing*side/2,160)
  if pose in ('point','reach','offer','phone','hold') and side==face:
   if hand_target is not None:hand=hand_target
   else:hand=p(side*55,110)
   elbow=((shoulder[0]+hand[0])/2+side*6*s,(shoulder[1]+hand[1])/2+20*s)
  if pose=='hold' and side!=face:hand=p(side*8,118);elbow=p(side*56,121)
  d.joint(shoulder,elbow,shirt,18*s);d.joint(elbow,hand,skin,13*s);d.el((hand[0]-7*s,hand[1]-7*s,hand[0]+7*s,hand[1]+7*s),skin,INK,.7)
 return p

def baby(d,x,y,s,t=0):
 r=lambda a,b,c,e:(x+a*s,y+b*s,x+c*s,y+e*s)
 d.el(r(-32,-26,31,23),'#f1d4a9',INK,1.1);d.el(r(-16,-28,15,0),'#c98b69',INK,.7)
 d.arc(r(-10,-18,-2,-9),0,180,INK,1);d.arc(r(4,-18,12,-9),0,180,INK,1)
 d.line([(x-24*s,y-4*s),(x+20*s,y+18*s)],'#dca76c',2*s);d.line([(x+24*s,y-5*s),(x-20*s,y+17*s)],'#dca76c',2*s)

def phone(d,x,y,s,lit=True):
 d.box((x-20*s,y-35*s,x+20*s,y+35*s),INK,r=5*s);d.box((x-16*s,y-29*s,x+16*s,y+28*s),CREAM if lit else GRAY,r=3*s)
 for j in range(3):d.box((x-10*s,y-16*s+j*11*s,x+9*s,y-13*s+j*11*s),TEAL if j==0 else MID,r=1*s)

def sheet(d,x,y,s,mark=False):
 d.box((x-31*s,y-42*s,x+31*s,y+42*s),CREAM,INK,1,r=3*s);d.box((x-23*s,y-34*s,x+14*s,y-27*s),TEAL,r=1*s)
 for j in range(3):d.line([(x-23*s,y-14*s+j*13*s),(x+18*s,y-14*s+j*13*s)],MUTED,1.4*s)
 if mark:d.line([(x+6*s,y+24*s),(x+12*s,y+29*s),(x+24*s,y+11*s)],GREEN,2*s)

def home(d,t,light=True):
 # layered interior, architecture and real-world objects; central action below hook safe zone
 d.box((0,0,540,645),'#e6ddc6');d.box((0,645,540,960),'#bca78b');d.box((0,630,540,647),'#94856c');d.box((74,673,459,833),'#b3a38c',r=40);d.box((94,693,439,812),'#c4b499',r=30)
 for x in range(-200,650,100):d.line([(270,640),(x,960)],'#a9967d',1)
 d.box((34,116,208,323),CREAM,INK,2,r=8);d.box((44,126,198,313),'#accac0' if light else '#304c58')
 d.box((48,236,194,311),'#8bb3a3' if light else '#507376')
 for x,h in [(52,57),(86,82),(124,42),(162,61)]:d.box((x,311-h,x+27,311),'#729f91' if light else '#52656e')
 d.line([(121,126),(121,313)],CREAM,4);d.line([(44,219),(198,219)],CREAM,4)
 d.box((255,205,516,220),'#95816b',r=3);d.box((402,132,486,199),CREAM,INK,1,r=5);d.poly([(410,190),(435,165),(449,181),(469,155),(478,190)],TEAL);d.el((415,143,429,156),OCHRE);d.box((271,133,323,205),'#d6b991',INK,1,r=4)
 d.box((281,147,314,185),'#b8c5a4',r=3);d.box((345,142,359,205),'#a77c54',r=2);d.box((364,160,378,205),NAVY,r=2);d.box((388,155,398,205),TEAL,r=2)
 d.box((40,388,203,514),'#8da99a',INK,1.5,r=14);d.box((32,461,214,533),'#6b9184',INK,1.5,r=8);d.box((44,528,59,556),INK);d.box((190,528,205,556),INK)
 # lamp, plant, soft ceiling light
 d.box((468,410,475,611),'#605c50',r=3);d.poly([(439,400),(505,400),(492,354),(452,354)],'#d5aa64',INK,1)
 d.box((450,607,492,615),'#706554',r=4)
 d.box((14,568,62,627),'#af7654',INK,1,r=5)
 for x,y in [(22,559),(48,543),(38,514),(56,569)]:d.line([(38,575),(x,y)],GREEN,2);d.el((x-11,y-18,x+12,y+12),'#88a575',INK,1)

def office(d,t):
 d.box((0,0,540,960),'#d3ddd3');d.box((0,650,540,960),'#b4b0a0')
 d.box((30,130,238,350),CREAM,INK,2,r=9);d.box((40,142,228,338),'#a7c8c1')
 for x,h in [(43,105),(86,145),(132,80),(176,124)]:d.box((x,338-h,x+39,338),'#789e98');
 d.line([(134,142),(134,338)],CREAM,4);d.line([(40,240),(228,240)],CREAM,4)
 for x in (300,405):
  d.box((x,170,x+100,458),'#8fa89b',INK,1,r=4)
  for j in range(3):d.box((x+8,190+j*83,x+92,255+j*83),'#a8beb0',INK,1,r=4);d.box((x+39,218+j*83,x+61,223+j*83),INK,r=2)
 d.box((0,630,540,652),'#a59886')

def desk(d,x=270,y=630,w=410):
 d.box((x-w/2,y,x+w/2,y+24),'#8b7054',INK,1.3,r=6);d.box((x-w/2+18,y+24,x-w/2+32,y+174),'#826951',r=3);d.box((x+w/2-32,y+24,x+w/2-18,y+174),'#826951',r=3)

def crib(d,x,y,s,t=0,withbaby=True):
 d.box((x-98*s,y-8*s,x+98*s,y+82*s),'#e8d9bd',INK,1.6,r=10*s)
 if withbaby:baby(d,x,y+10*s,.85*s,t)
 d.box((x-102*s,y+28*s,x+102*s,y+43*s),'#a88863',INK,1,r=4*s)
 for j in range(-3,4):d.box((x+j*26*s-3*s,y+36*s,x+j*26*s+3*s,y+78*s),'#b6996f',r=2*s)
 d.box((x-102*s,y+78*s,x+102*s,y+87*s),'#a88863',INK,1,r=4*s)
 for k in (-1,1):d.box((x+k*82*s-6*s,y+87*s,x+k*82*s+6*s,y+116*s),'#826a51',r=3*s)

def calendar(d,x,y,w,h,count=5,highlight=7,progress=1):
 d.box((x,y,x+w,y+h),CREAM,INK,1.8,r=12);d.box((x,y,x+w,y+42),GREEN,r=10)
 d.txt(x+w/2,y+20,'DIAS DE LICENÇA',16,CREAM)
 cw=(w-20)/7;ch=(h-62)/2
 for j in range(14):
  xx=x+10+(j%7)*cw;yy=y+50+(j//7)*ch
  active=j<count and j<count*progress
  d.box((xx+1,yy+1,xx+cw-3,yy+ch-4),LIGHT if active else '#e4e4d5',TEAL if j+1==highlight else None,2,r=4)
  d.txt(xx+cw/2,yy+ch/2-2,str(j+1),max(12,min(int(ch*.36),int(cw*.48))),INK if active else '#8ea095' if j+1>count else INK)
  if j+1==highlight:d.el((xx+cw-11,yy+5,xx+cw-4,yy+12),RUST)

def board(d,kind,t):
 d.box((0,0,540,960),'#e0e8d8');d.box((0,660,540,960),'#b8cebd')
 d.box((40,292,500,674),CREAM,INK,2,r=20)
 if kind in ('timeline','calendar5','calendar10'):
  if kind=='timeline':
   for i,(yy,label,val,col) in enumerate([(365,'2027','10',TEAL),(460,'2028','15',TEAL),(554,'2029*','20',OCHRE)]):
    d.txt(105,yy,label,19);d.box((170,yy-22,170+int(val)*10*ease(t*1.2+.2*i),yy+22),col,r=6);d.txt(445,yy,val+' dias',20)
   d.txt(270,628,'*condição fiscal',17,RUST)
  else:calendar(d,71,365,398,230,5 if kind=='calendar5' else 10,7,ease(t*1.4))
 elif kind=='money':
  for x,lab in [(122,'EMPRESA'),(417,'INSS')]:d.box((x-74,365,x+74,435),TEAL,r=8);d.txt(x,400,lab,17,CREAM)
  d.line([(338,400),(200,400)],INK,4);d.poly([(200,400),(216,389),(216,411)],INK)
  d.txt(270,474,'REEMBOLSO',20);d.txt(270,543,'Outros casos: direto do INSS',17)
  d.el((246,572,294,620),OCHRE,INK,1);d.txt(270,596,'R$',16)
 elif kind=='request':
  sheet(d,170,460,2,True);phone(d,380,460,1.7);d.txt(270,611,'COMUNICAR E CONFERIR',17)
 else:
  crib(d,270,465,1.0,t);d.txt(270,616,'TEMPO DE CUIDADO',20)
 return d

def scene(kind,t,dur,style='action'):
 t=max(0,t);u=ease(t/max(.6,min(2.5,dur*.75)));d=Draw(CREAM)
 if style=='explain' and kind in ('calendar5','calendar10','timeline','money','request','care','limit','comparison'):
  return board(d,kind if kind!='comparison' else 'timeline' if kind=='comparison' else 'care',t).im
 if kind in ('home_birth','care','hook','return','closing','limit','appointment','calendar5','calendar10','timeline','comparison'):
  home(d,t,kind!='home_birth')
  if kind in ('calendar5','calendar10','appointment','timeline','comparison'):
   # Same family: caregiver looks at calendar rather than posing frontally.
   person(d,'father',120,370,.90,t,'point',1,'concerned',hand_target=(240,480))
   if kind=='timeline':
    d.box((220,355,510,602),CREAM,INK,2,r=12);d.txt(365,381,'PRÓXIMAS ETAPAS',15)
    for j,(yr,val) in enumerate([('2027',10),('2028',15),('2029*',20)]):
     yy=426+j*50;d.txt(254,yy,yr,13);d.box((293,yy-11,293+val*6*ease(t*1.3+.18*j),yy+11),TEAL if j<2 else OCHRE,r=3);d.txt(474,yy,str(val),15)
    d.txt(365,581,'* condição fiscal',13,RUST)
   else:
    count=5 if kind in ('calendar5','appointment') else 10
    calendar(d,220,360,290,250,count,7,1 if kind=='appointment' else u)
   desk(d,270,694,430)
   if kind=='appointment':sheet(d,360,664,.72);d.txt(362,729,'CONSULTA • DIA 7',13,CREAM)
  elif kind=='home_birth':
   person(d,'mother',160,367,.9,t,'hold',1,'calm',hand_target=(190,478));baby(d,182,472,1,t)
   hx=lerp(380,342,u);person(d,'father',hx,372,.94,t,'walk',-1,'calm');d.box((353,647,419,706),NAVY,INK,1,r=8);d.arc((372,632,401,658),180,360,INK,3)
  elif kind=='return':
   person(d,'mother',142,367,.88,t,'hold',1,'concerned',hand_target=(174,477));baby(d,167,470,1,t);x=lerp(370,440,u);person(d,'father',x,373,.94,t,'walk',1,'concerned');
   d.box((447,297,534,645),'#b69a7d',INK,2);d.box((457,308,525,634),'#d3baa0',r=4);d.el((505,467,514,476),INK)
  elif kind in ('care','limit'):
   # A tangible caregiving task: reaches for bottle, then brings it to the crib.
   hand=(lerp(210,282,u),lerp(530,565,u));person(d,'father',161,365,.94,t,'reach',1,'calm',hand_target=hand)
   person(d,'mother',406,380,.85,t,'wait',-1,'calm');crib(d,292,567,.83,t)
   d.box((hand[0]-8,hand[1]-25,hand[0]+8,hand[1]),CREAM,INK,1,r=4);d.box((hand[0]-5,hand[1]-31,hand[0]+5,hand[1]-24),OCHRE,r=2)
  else:
   person(d,'mother',142,369,.92,t,'hold',1,'calm',hand_target=(178,479));baby(d,172,468,.91,t)
   person(d,'father',392,370,.94,t,'reach',-1,'concerned',hand_target=(320,500));phone(d,320,496,.54)
   desk(d,270,681,410);sheet(d,267,657,.62)
 elif kind in ('money','request','work','pay','employer'):
  office(d,t)
  # father presents paperwork and office worker accepts it after the handoff.
  hx=lerp(185,266,u);hy=lerp(520,530,u)
  person(d,'father',130,374,.93,t,'offer',1,'concerned',hand_target=(hx,hy));person(d,'boss',409,371,.93,t,'reach',-1,'calm',hand_target=(lerp(350,277,u),hy));sheet(d,hx,hy,.66,u>.75)
  desk(d,270,650,440)
  d.box((318,576,440,650),NAVY,INK,1,r=5);d.box((326,583,432,640),'#c6dfd0',r=3);d.line([(379,650),(379,671)],INK,3)
  if kind in ('money','pay'):
   # Document transforms into a payment confirmation shown clearly on the screen.
   d.box((332,600,424,632),CREAM,r=2);d.txt(378,616,'PAGAMENTO',11,GREEN)
  elif kind=='request':d.txt(379,612,'SOLICITAÇÃO',11,GREEN)
 else:return board(d,kind,t).im
 return d.im
# Camera plans emphasize actions, with editorial text added afterward at native resolution.
_scene=scene
def scene(kind,t,dur,style='action'):
 im=_scene(kind,t,dur,style)
 if style=='explain' and kind in ('timeline','calendar5','calendar10','money','request','care','limit','comparison'):return im
 # 9:16 crop of the same spatial scene, not arbitrary enlargements of the whole frame.
 # Preserve the recipient and object during handover; use close reactions selectively.
 p= min(1,max(0,t/max(.2,dur)))
 widths={'home_birth':465,'appointment':440,'calendar5':440,'calendar10':440,'timeline':455,'comparison':455,'care':445,'limit':445,'return':470,'hook':470,'closing':465,'money':470,'work':470,'employer':470,'pay':470,'request':470}
 w=widths.get(kind,470);w-=8*ease(p)
 cx=270
 if kind in ('calendar5','calendar10','timeline','comparison','appointment'):cx=287
 cy=470 if kind in ('home_birth','care','limit','closing','hook','return') else 470
 h=w*16/9;left=max(0,min(540-w,cx-w/2));top=max(0,min(960-h,cy-h/2+55))
 return im.crop((q(left),q(top),q(left+w),q(top+h))).resize((W,H),Image.Resampling.LANCZOS)
# Extended action grammar: actual decisions shown as matched shots rather than more cards.
_old_scene=scene
def scene(kind,t,dur,style='action'):
 if kind in ('together','five_work','five_family','satchel','calendar_replay','payment_home','adoption','request_direct','time_choice','question_close'):
  u=ease(t/max(.6,min(2.5,dur*.75)));d=Draw(CREAM)
  if kind in ('five_work','request_direct'):
   office(d,t);person(d,'father',143,371,.95,t,'phone',1,'concerned',hand_target=(203,503));phone(d,204,503,.67);person(d,'boss',410,372,.90,t,'point',-1,'concerned',hand_target=(342,516));desk(d,270,650)
   d.el((286,290,340,344),CREAM,INK,2);d.line([(313,317),(313+18*math.sin(t*1.4),317-18*math.cos(t*1.4))],INK,2);d.line([(313,317),(319,302)],INK,2)
   d.box((342,611,431,648),NAVY,r=4);d.txt(386,629,'TRABALHO',13,CREAM)
  elif kind=='together':
   home(d,t);d.box((403,270,539,645),'#c19c7b',INK,2);d.box((414,284,529,631),'#ddc5a5',r=4);d.el((510,463,518,471),INK)
   mx=lerp(175,250,u);fx=lerp(308,384,u);person(d,'mother',mx,365,.88,t,'hold',1,'calm',hand_target=(mx+28,469));baby(d,mx+25,463,.88,t)
   hand=(fx+40,515);person(d,'father',fx,371,.91,t,'offer',1,'calm',hand_target=hand);d.arc((hand[0]-15,hand[1]-7,hand[0]+15,hand[1]+22),180,360,INK,2);d.box((hand[0]-27,hand[1]+12,hand[0]+27,hand[1]+67),NAVY,INK,1,r=7)
  elif kind=='five_family':
   home(d,t);d.box((410,270,539,645),'#c19c7b',INK,2);d.box((420,284,530,631),'#ddc5a5',r=4)
   mx=lerp(202,290,u);person(d,'mother',mx,369,.91,t,'hold',1,'concerned',hand_target=(mx+30,473));baby(d,mx+28,465,.9,t)
   d.box((mx+45,540,mx+95,604),NAVY,INK,1,r=6);d.arc((mx+55,525,mx+85,555),180,360,INK,2)
  elif kind=='satchel':
   home(d,t);d.box((412,270,539,645),'#c19c7b',INK,2);d.box((424,283,530,630),'#ddc5a5',r=4)
   person(d,'mother',154,370,.88,t,'hold',1,'calm',hand_target=(184,478));baby(d,181,472,.9,t)
   fx=lerp(385,320,u);h=(fx+33,lerp(529,477,u));person(d,'father',fx,369,.94,t,'reach',1,'calm',hand_target=h)
   d.arc((h[0]-15,h[1]-7,h[0]+15,h[1]+20),180,360,INK,2);d.box((h[0]-27,h[1]+11,h[0]+27,h[1]+66),NAVY,INK,1,r=7)
  elif kind=='payment_home':
   home(d,t);hx=lerp(225,287,u);hy=491;person(d,'father',151,368,.93,t,'offer',1,'curious',hand_target=(hx,hy));phone(d,hx,hy,.72);person(d,'mother',394,379,.85,t,'point',-1,'calm',hand_target=(hx+26,hy+8));desk(d,270,651)
   d.box((216,296,416,334),CREAM,INK,1,r=5);d.txt(316,315,'QUEM PAGA?',15)
  elif kind=='adoption':
   home(d,t);person(d,'father',145,371,.91,t,'reach',1,'calm',hand_target=(230,511));person(d,'mother',395,375,.88,t,'hold',-1,'calm',hand_target=(365,478));baby(d,361,473,.9,t);sheet(d,230,511,.66,False);desk(d,270,650)
  elif kind=='time_choice':
   # Return to home and the task of caring: continuity, not a new faceless graphic.
   home(d,t);h=(lerp(204,272,u),lerp(529,565,u));person(d,'father',158,365,.94,t,'reach',1,'calm',hand_target=h);person(d,'mother',407,377,.86,t,'wait',-1,'calm');crib(d,290,563,.83,t);d.box((h[0]-8,h[1]-24,h[0]+8,h[1]),CREAM,INK,1,r=4);d.box((h[0]-5,h[1]-30,h[0]+5,h[1]-24),OCHRE,r=2)
  else:return _old_scene('return' if kind=='question_close' else 'calendar10',t,dur,style)
  # crop medium; larger characters, keep hand contact, room context, captions independent
  w=465-7*u;h=w*16/9;cx=270;cy=520;left=max(0,min(540-w,cx-w/2));top=max(0,min(960-h,cy-h/2));return d.im.crop((q(left),q(top),q(left+w),q(top+h))).resize((W,H),Image.Resampling.LANCZOS)
 return _old_scene(kind,t,dur,style)
# Visual grammar with intentional alternate framing, maintaining same cast and spatial continuity.
_scene_with_context=scene
def scene(kind,t,dur,style='action'):
 im=_scene_with_context(kind,t,dur,style)
 if style!='action' or kind in ('closing','question_close') or dur<3:return im
 # In a long beat, move once from establishing medium to a detail. This is a cut, not a zoom tween.
 # The framing choices retain the active prop and the people causing the change.
 if t>1.75 and (t<dur-.45 or dur>3.2):
  centers={'return':(.64,.49),'satchel':(.6,.47),'calendar5':(.65,.49),'calendar10':(.65,.49),'calendar_replay':(.65,.49),'appointment':(.66,.47),'timeline':(.66,.48),'payment_home':(.51,.49),'request_direct':(.5,.48),'adoption':(.52,.48),'time_choice':(.48,.53),'five_work':(.44,.5),'five_family':(.49,.48),'together':(.55,.46),'care':(.5,.5),'limit':(.5,.5)}
  cx,cy=centers.get(kind,(.5,.48));scale=.76 if kind in ('calendar5','calendar10','appointment','timeline','payment_home','request_direct','time_choice') else .82
  w=W*scale;h=H*scale;left=max(0,min(W-w,cx*W-w/2));top=max(0,min(H-h,cy*H-h/2));im=im.crop((round(left),round(top),round(left+w),round(top+h))).resize((W,H),Image.Resampling.LANCZOS)
 return im
_camera_scene=scene
def scene(kind,t,dur,style='action'):
 if kind!='request_direct':return _camera_scene(kind,t,dur,style)
 d=Draw(CREAM);home(d,t);u=ease(t/1.6);hand=(lerp(270,285,u),lerp(535,505,u));person(d,'father',237,363,1.0,t,'phone',1,'curious',hand_target=hand);phone(d,hand[0],hand[1],.78)
 d.box((318,340,492,440),CREAM,INK,1.5,r=12);d.txt(405,367,'INSS',24,GREEN);d.txt(405,405,'OUTROS CASOS',12,GREEN)
 w=430;h=w*16/9;im=d.im.crop((q(65),q(128),q(65+w),q(128+h))).resize((W,H),Image.Resampling.LANCZOS);return im

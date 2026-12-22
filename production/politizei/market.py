"""Procedural checkout set. Camera uses metres in a right-handed view, y up."""
import os,math,functools
os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE","true")
import moderngl as gl
import trimesh as tm
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from math import sin,cos,pi
from functools import lru_cache

W,H=1080,1920
F='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
@lru_cache(None)
def font(n):return ImageFont.truetype(F,n)
ctx=gl.create_standalone_context(backend='egl')
# Multisample geometry at full output resolution. Reading the single-sample
# resolve keeps captions at native resolution and leaves audio/timing untouched.
class AntialiasedFramebuffer:
    def __init__(self, context, size):
        self.context=context
        if context.max_samples < 4:
            raise RuntimeError('4x MSAA unavailable: use the supported software EGL renderer')
        self.draw=context.simple_framebuffer(size,components=3,samples=4)
        self.resolved=context.simple_framebuffer(size,components=3)
    def use(self):
        self.draw.use()
    def read(self, **kwargs):
        self.context.copy_framebuffer(self.resolved,self.draw)
        return self.resolved.read(**kwargs)

fb=AntialiasedFramebuffer(ctx,(W,H))
fb.use()
ctx.enable(gl.DEPTH_TEST)
program=ctx.program(vertex_shader="""
#version 330
uniform mat4 vp,model;
in vec3 pos,nor;
out vec3 normal;
out vec2 uv;
void main(){
 gl_Position=vp*model*vec4(pos,1.);
 normal=transpose(inverse(mat3(model)))*nor;
 uv=vec2(.5+.5*pos.x,.5-.5*pos.y);
}""",fragment_shader="""
#version 330
uniform vec3 color;
uniform sampler2D stamp;
uniform bool printed;
in vec3 normal;
in vec2 uv;
out vec4 frag;
void main(){
 vec3 n=normalize(normal);
 float l=max(0.,dot(n,normalize(vec3(-.48,.8,.7))));
 float r=max(0.,dot(n,normalize(vec3(1.,.4,-.3))));
 float glow=.14*pow(max(0.,dot(n,normalize(vec3(-.3,.7,1.)))),22.);
 vec3 a=printed?texture(stamp,uv).rgb:color;
 frag=vec4(a*(vec3(.60,.63,.69)+l*vec3(.50,.44,.35)+vec3(.17,.17,.14)*r)+glow+vec3(.07,.05,.035)*r,1.);
}""")
def mesh(m,flat=False):
 v=m.triangles.reshape(-1,3)
 n=np.repeat(m.face_normals,3,0) if flat else m.vertex_normals[m.faces.flatten()]
 return ctx.vertex_array(program,[(ctx.buffer(np.column_stack([v,n]).astype('f4').tobytes()),'3f 3f','pos','nor')])
orb=mesh(tm.creation.icosphere(subdivisions=3))
box=mesh(tm.creation.box(extents=[2,2,2]),True)
@lru_cache(None)
def paper(label):
 receipt=label=='NOTA'
 w,h=(640,960) if receipt else (760,760)
 im=Image.new('RGB',(w,h),'#fff6de')
 d=ImageDraw.Draw(im)
 green='#103e34'
 def text(y,t,z,c=green):d.text((w/2,y),t,font=font(z),anchor='mm',fill=c)
 if receipt:
  text(86,'MERCADO',65)
  text(160,'NOTA FISCAL',32)
  for y in [222,476,635,799]:d.line((45,y,w-45,y),fill='#7e9188',width=5)
  for i in range(3):
   y=270+70*i
   for x,u in [(55,230+40*i),(420,538)]:d.rounded_rectangle((x,y,u,y+18),7,fill='#899e92')
  d.rounded_rectangle((40,500,600,612),16,fill='#cfeb86')
  text(556,'TRIBUTOS',56)
  for i in range(2):d.rectangle((55,682+60*i,535-60*i,695+60*i),fill='#91a096')
  for j in range(54):d.rectangle((80+9*j,848,83+9*j+j%4,918),fill=green)
 else:
  d.rectangle((0,0,w,209),fill=green)
  text(111,label,97,'#f8f7e8')
  text(435,'01',321)
  text(669,'2027',67)
 tex=ctx.texture((w,h),3,im.tobytes());tex.build_mipmaps()
 return tex
def transform(x,y,z,rz=0,ry=0,rx=0):
 c,s=cos(rz),sin(rz);a,b=cos(ry),sin(ry);u,v=cos(rx),sin(rx)
 return np.array([[c*a,c*b*v-s*u,c*b*u+s*v,x],[s*a,s*b*v+c*u,s*b*u-c*v,y],[-b,a*v,a*u,z],[0,0,0,1]],dtype='f4')
I=transform(0,0,0)
@lru_cache(None)
def rgb(c):return tuple(k/255 for k in bytes.fromhex(c))
def draw(m,x,y,z,w,h,d,col,parent=I,ang=0,label=None):
 model=parent@transform(x,y,z,ang)
 model[:3,:3]*=[w,h,d]
 program['model'].write(model.T.tobytes())
 program['color'].value=rgb(col)
 program['printed'].value=bool(label)
 if label:paper(label).use(0)
 m.render()
def ball(*p):draw(orb,*p)
def cube(*p):draw(box,*p)
skin='bb734f';hair='341e28';dark='172831';mint='247c72';cream='fff0d8'
def shopper(t):
 a=.035*sin(t*2)
 bod=transform(-.08+a,-.25,0)
 ball(0,-.5,0,1.09,1.32,.61,mint,bod)
 ball(0,.42,.05,.40,.46,.40,skin,bod)
 ball(0,.22,.08,.51,.14,.49,'154944',bod)
 face=bod@transform(0,1.28+a,0,.065*sin(t*1.8)-.068,.10*sin(t*1.24),.13+.055*sin(t*2.6))
 ball(0,.04,-.16,.97,1.12,.85,hair,face)
 for s in [-1,1]:
  ball(.82*s,-.06,-.02,.17,.24,.16,skin,face)
  ball(.84*s,-.25,.11,.075,.085,.07,'ffcd6a',face)
 ball(0,-.07,.06,.842,.955,.817,skin,face)
 for j in range(10):
  theta=.13+j*.316
  ball(.8*cos(theta),.10+.83*sin(theta),.11,.24,.29,.34,hair,face)
 ball(-.18,.68,.53,.70,.30,.28,hair,face,.28)
 ball(.52,.62,.45,.35,.26,.33,hair,face,-.57)
 blink=max(.07,min(1,abs((t+.4)%3.6-1.8)*11))
 for s in [-1,1]:
  x=s*.32
  ball(x,.025,.82,.144,.104*blink,.055,'fff2dc',face)
  ball(x-s*.018+.02*sin(t*3),-.01,.87,.069,.081*blink,.037,dark,face)
  if blink>.75:ball(x-.018-s*.018+.02*sin(t*3),.014,.91,.018,.017,.009,cream,face)
  ball(x,.258+.025*sin(t*2+s),.785,.18,.044,.045,hair,face,-s*.27)
 ball(0,-.175,.862,.114,.134,.115,'ac5a3e',face)
 ball(.015,-.445,.803,.14,.026,.03,'612f31',face,.04)
 for s in [-1,1]:
  ball(s*.95,-.54,.20,.31,.82,.35,mint,bod,s*.23)
  ball(s*.78,-.7,.702,.26,.62,.26,skin,bod,-s*.58)
 receipt(t,bod)

def receipt(t,bod,hands=True):
 slip=bod@transform(.04*sin(t*2),-.71+.05*sin(t*2.3),1.12,.03*sin(t*1.8),-.09,-.10)
 cube(0,0,0,.465,.71,.018,cream,slip,0,'NOTA')
 if not hands:return
 for s in [-1,1]:
  ball(.5*s,-.23,.00,.168,.206,.138,skin,slip)
  ball(.422*s,-.166,.10,.077,.168,.078,skin,slip,-s*.29)
def shelves():
 cube(0,1,-4.3,12,8,.15,'527972')
 for i in range(4):
  y=1.46-1.22*i
  cube(0,y-.52,-3.48,8,.065,.55,'c88e59')
  for j in range(-7,8):
   x=j*.60
   col=['e78955','32837d','edc577','ac4c30','7aa588'][(i*3+j//3)%5]
   cube(x,y-.026,-3.41,.233,.404,.24,col)
   cube(x,y,-3.15,.193,.145,.02,'ffdfa1')
 for s in [-1,1]:
  cube(2.5*s,1,-3.08,.084,4,.42,'185e5c')
  cube(2.05*s,3.27,-2.4,1.76,.057,.25,'fffad4')
 cube(0,-2.19,0,7,.38,2.4,'9e6149')
 cube(0,-1.80,0,7,.07,2.4,'edc298')
def grocery():
 cube(-1.41,-1.23,.21,.46,.51,.4,'d5a263')
 for k in range(3):
  ball(-1.7+.28*k,-.66,.17,.205,.60,.20,'f5ba62',I,.28-k*.26)
 for i in range(3):
  x=1.05+.28*i
  ball(x,-1.51,.70,.24,.22,.24,['d34e34','a8c54c','ed7338'][i])
  ball(x+.05,-1.27,.7,.10,.044,.069,'216042',I,.35)
def register(t):
 cube(0,-.88,0,1.13,.50,.65,'233544')
 cube(0,-.27,0,1.18,.12,.68,'43606a')
 cube(.07,.60,.03,.152,.85,.16,dark)
 cube(0,1,.19,1,.67,.2,dark)
 cube(0,1,.410,.88,.56,.022,'64c9ad')
 for i in range(4):
  cube(-.44+.16*(i%3),1.33-i*.22,.46,.36+.16*(i%3),.045,.02,'215858')
 for i in range(3):
  for j in range(4):cube(-.73+j*.28,-.56-i*.23,.67,.103,.078,.04,cream)
 cube(.68,-.77,.68,.23,.31,.055,'f47849')
 cube(.55,-.17,.7,.35,.034,.03,'131e20')
 cube(.55,.22+.16*sin(t*2),.72,.258,.4+.16*sin(t*2),.012,cream,I,0,'NOTA')
def calendar(t,label,progress):
 base=transform(0,.26,1,-.045,.13*sin(t),-.07)
 cube(0,0,-.11,1.213,1.21,.11,'ac7951',base)
 cube(0,0,.02,1.16,1.16,.03,cream,base,0,label)
 if progress<.5:
  page=base@transform(0,1.16,.06,0,0,-pi*progress)
  cube(0,-1.16,0,1.16,1.16,.024,cream,page,0,'JANEIRO')
 for j in range(-2,3):
  ball(j*.42,1.139,.10,.067,.157,.077,'ccad75',base)
def scene(t,kind,dt):
 ctx.clear(.12,.28,.23,1,depth=1)
 pan=.08*sin(t*1.24)
 x,y,dist=pan,.24,7.1-.105*min(dt,5)
 if kind=='opening':y=.93
 if kind=='slip':x,y,dist=.04*sin(t*2),-1.18,4.90-.06*min(dt,4)
 if kind in ('jan','mar','flip'):y,dist=.05,7.85
 if kind=='face':x,y,dist=pan,.86,5.05+.14*cos(dt)
 if kind in ('goods','buyer'):x,y,dist=pan,.86,7.55-.09*min(dt,5)
 f=2.05
 a=np.array([[f*16/9,0,0,0],[0,f,0,0],[0,0,-1.002,-.2002],[0,0,-1,0]],dtype='f4')
 program['vp'].write((a@transform(-x,-y,-dist)).T.tobytes())
 shelves()
 if kind in ['jan','flip','mar']:
  calendar(t,'JANEIRO' if kind=='jan' else 'MARÇO',min(1,dt/.87) if kind=='flip' else 1)
 elif kind=='till':register(t)
 elif kind=='slip':receipt(t,transform(-.04,-.25,0),hands=False)
 else:
  shopper(t)
  grocery()
 return Image.frombytes('RGB',(W,H),fb.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

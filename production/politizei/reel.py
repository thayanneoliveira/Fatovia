"""Private issue render from one exact script, cached Algenib audio and timed captions."""
import json,sys,bisect,math,subprocess
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageFont,ImageDraw
from fatovia.muse_package import issue,sha,write
from fatovia.narration import payload,STYLE,validate_wav
from fatovia.reel_captions import phrase_groups,timed_captions
from fatovia.reel_art import v,human

day=sys.argv[1]
row,=[x for x in issue(day)['pieces'] if x['format']=='reel']
out=Path('video')/row['slug']
out.mkdir(parents=True,exist_ok=True)
fp,=Path('voice').glob('*.wav')
seal=json.loads(fp.with_suffix('.json').read_text())
request=payload(row['script'],STYLE+" Read verbatim at 158 words per minute in Brazilian Portuguese.")
assert seal['request_sha256']==sha(json.dumps(request,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
assert seal['voice']=='Algenib' and sha(fp.read_bytes())==seal['sha256']
from pace import pace,alignment
fp,duration=pace(fp,row['script'])
if not 15<=duration<=120:raise ValueError('duration')
script='\n'.join(row['script'].strip().splitlines()).replace('\n\n','\n')
words=[dict(start=a,end=b,text=c.strip()) for a,b,c in alignment(fp,duration,script) if a<b]
aligned,audit=timed_captions(script,len(script.splitlines()),words,duration)
groups=phrase_groups(aligned)
ts=[w[0]['start'] for _,w in groups]
(out/'captions.json').write_text(json.dumps([aligned,audit],ensure_ascii=False))
v.S=2
D='#052e26';C='#FFF9EB';L='#D2F382';T='#95CDBD';G='#165644';Y='#F5AC76';M='#D9E9DC'
@lru_cache(100)
def font(z,b=True):
 face='DejaVuSerif-Bold' if b==2 else 'DejaVuSans-Bold' if b else 'DejaVuSans'
 return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/'+face+'.ttf',int(z*2))
v.ft=font
logo=Image.open('assets/fatovia-approved.png').convert('RGB')
def badge(a,x,y,z):
 mask=Image.new('L',(z,z));ImageDraw.Draw(mask).ellipse((0,0,z-1,z-1),fill=255)
 a.im.paste(logo.resize((z,z)),(x-z//2,y-z//2),mask)
plan=json.loads(Path('production/politizei/scenes',day+'.json').read_text())
assert plan['script_sha256']==sha(row['script'].encode())
if plan.get('renderer')=='market-3d':
 from vertical import render
 final=render(row,plan,aligned,groups,fp,duration,out)
 if final:write(row,[final])
 sys.exit()
scenes=plan['scenes']
starts=[aligned[j]['start'] for j,*_ in scenes]
if scenes[0][0]!=0 or any(a>=b for a,b in zip(starts,starts[1:])):
 raise ValueError('scene anchors must advance with the narration')
# Compose action in the full vertical frame. Captions have a fixed safe
# strip, but the image never sits in a reusable title/card/subtitle shell.
def frame(t):
 a=v.A(Image.new('RGB',(1080,1920),D))
 if t>=duration:
  badge(a,528,890,350);a.text(264,590,'@fato.via',24,L);return a.im
 i=max(0,bisect.bisect_right(starts,t)-1)
 _,tag,title,detail,kind=scenes[i]
 dt=t-starts[i];next_t=starts[i+1] if i+1<len(starts) else duration
 u=v.ease(min(1,dt/max(.5,(next_t-starts[i])*.73)))
 txt,box,line,cir=a.text,a.box,a.line,a.e
 def phone(x,y,s):
  box(x-59*s,y-107*s,118*s,214*s,'#122426',17*s)
  box(x-51*s,y-97*s,102*s,194*s,M,12*s)
  box(x-18*s,y-92*s,36*s,7*s,G,3*s)
  box(x-38*s,y-42*s,76*s,29*s,T,8*s)
  box(x-38*s,y+3*s,51*s,12*s,'#658579',4*s)
  box(x-14*s,y+78*s,28*s,5*s,G,2*s)
 def lock(x,y,s):
  box(x-33*s,y-58*s,66*s,88*s,T,27*s)
  box(x-22*s,y-46*s,44*s,66*s,'#214655',18*s)
  box(x-52*s,y-13*s,104*s,83*s,D,12*s)
  cir(x-8*s,y+12*s,16*s,16*s,L);box(x-4*s,y+20*s,8*s,22*s,L,3*s)
 def grid(offset=0):
  for j in range(12):
   line([(0,270+j*45),(540,215+j*45)],'#315461',1)
  for j in range(8):
   line([(85*j,180),(85*j-95,925)],'#315461',1)
 def desk(y,color='#806659'):
  a.poly([(0,y+45),(540,y),(540,918),(0,950)],color)
  for j in range(6):
   line([(0,y+72+j*29),(540,y+29+j*29)],'#947765',1)
 def document(x,y,w=179,h=229,palette=C):
  box(x+7,y+9,w,h,'#233433',11);box(x,y,w,h,palette,10)
  box(x+21,y+30,w-43,10,G,3)
  for j in range(5):
   z=y+round(h*(.35+j*.1));line([(x+21,z),(x+w-20-(j%3)*10,z)],'#6d9584',2)
 if kind=='call':
  # Stay with the person: the phone travels into the foreground.
  vbg='#34574f';box(0,0,540,960,vbg)
  box(307,171,198,285,'#152d3c',5)
  for j in range(9):
   x=317+j*20; y=343+(j*j*11)%50
   box(x,y,18,101-(y-343),'#2a4b54')
   for k in range(2):box(x+4,y+12+k*16,4,5,'#d8b681')
  for j in range(11):
   x=314+(j*29+int(t*19))%176;y=178+(j*25+int(t*49))%254
   line([(x,y),(x-3,y+11)],'#6e9a96',1)
  line([(407,171),(407,452)],'#527069',3)
  a.poly([(106,270),(28,596),(253,596),(150,270)],'#566b55')
  line([(123,247),(123,514)],'#838468',6)
  a.poly([(86,219),(155,219),(174,267),(66,267)],'#ebc495')
  box(32,483,468,190,'#547e72',22)
  x=328-25*u+math.sin(dt*21)*4*math.exp(-dt);y=522-40*u;s=.69+.12*u
  human(a,354,671,1.47,row['slug'],1,t)
  human(a,224,676,1.64,row['slug'],0,t,reach=(x-55*s,y+40*s))
  desk(567,'#715948')
  phone(x,y,s)
 elif kind=='data':
  box(0,0,540,960,'#193a46');grid()
  desk(645)
  box(190,244,294,408,'#13272e',17);box(201,255,272,379,'#244c57',12)
  box(303,644,65,49,'#15272d',6);box(250,689,168,16,'#15272d',6)
  box(201,714,292,53,'#26383d',8)
  for j in range(12):
   for k in range(3):box(211+22*j,722+12*k,14,6,'#668186',1)
  reach=(217+22*u,727+4*math.sin(16*dt)*u)
  human(a,169,765,1.18,row['slug'],2,t,reach=reach)
  for k,label in enumerate(v.wrap_cache(title,15,222)[:2]):txt(337,286+k*22,label,15,C,True)
  for j in range(3):
   p=v.ease(max(0,min(1,3*u-j)))
   if p>0:
    y=353+74*j
    box(221+14*(1-p),y,233,58,'#39616b',7)
    line([(237,y+19),(431,y+19)],T,3);line([(237,y+38),(399-j*23,y+38)],'#8baba3',2)
 elif kind=='lock':
  box(0,0,540,960,'#214655');grid()
  # The screen and closed lock are two separate objects. Resist implying unlock.
  phone(145-15*u,531,1.40+.14*u)
  lock(375,507+26*(1-u),1.22)
 elif kind=='clock':
  box(0,0,540,960,'#534b3e');desk(323,'#715343')
  document(101,424,341,293,'#fbefcf')
  cir(111,216,318,318,'#152e29');cir(127,232,286,286,C)
  for j in range(12):
   ang=math.pi*j/6;cir(266+116*math.sin(ang),371-116*math.cos(ang),8,8,G)
  ang=dt*1.35
  line([(270,375),(257,304)],G,8)
  line([(270,375),(270+98*math.sin(ang),375-98*math.cos(ang))],D,5)
  cir(264,369,12,12,G)
  if tag=='PRAZO PROPOSTO':txt(272,622,'48 h',46,D,2)
 elif kind in ('decision','audit'):
  box(0,0,540,960,'#332e29');desk(179)
  if kind=='decision':
   # Track a request document to the other side of the desk.
   document(232,428,229,278,'#b3cfb9')
   document(50+112*u,301+43*u,203,282)
   txt(150+112*u,505+43*u,'PEDIDO',23,D)
  else:
   document(83,212,376,486,'#f7ecd4')
   for j in range(4):
    y=378+64*j
    box(137,y,26,26,T,5)
    line([(192,y+12),(399,y+12)],G,3)
    q=max(0,min(1,u*4-j))
    if q>.1:line([(139,y+13),(146,y+18),(157,y+18-16*q)],D,4)
 elif kind=='senate':
  box(0,0,540,960,'#406774')
  cir(341,171,110,110,'#ebc794')
  for j in range(10):
   box(j*58,461+(j*39)%113,52,167,'#5d818a')
  a.poly([(0,590),(540,554),(540,960),(0,960)],'#638574')
  a.poly([(78,468),(271,343),(466,468)],'#e5dabc')
  for j in range(5):
   box(114+j*63,474,34,121,'#fbefce',4)
   box(108+j*63,591,47,11,'#e5dabc',2)
  for j in range(5):box(90-j*9,601+j*9,353+j*18,7,'#d9d3b1',0)
  # The moving document signals the next legislative step, not enactment.
  x=45+125*u; y=613+45*(1-u)
  document(x,y,106,123)
 else:raise ValueError('unreviewed scene type')
 badge(a,108,132,62)
 txt(77,65,'FATO.VIA',13,C,True,'lm');txt(471,65,plan['reference'],12,C,True,'rm')
 if kind=='senate' or tag=='AINDA NÃO É LEI':
  box(150,706,240,36,D,11);txt(270,724,'PROJETO, NÃO LEI',15,L)
 cap=v.wrap_cache(' '.join(groups[max(0,bisect.bisect_right(ts,t)-1)][0]),22,388)
 if len(cap)>3:raise ValueError('caption overflow')
 box(57,786,416,106,D,12)
 for j,l in enumerate(cap):txt(265,833+(j-(len(cap)-1)/2)*25,l,22,C)
 return a.im

target=out/'reel.mp4'
sheet=Image.new('RGB',(180*4,320*math.ceil(len(starts)/4)),D)
for j,start in enumerate(starts):sheet.paste(frame(start+.9).resize((180,320)),(180*(j%4),320*(j//4)))
sheet.save(out/'storyboard.jpg',quality=93)
if '--test' in sys.argv:sys.exit()
cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-i',str(fp),'-c:v','libx264','-threads','4','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-af','loudnorm=I=-16:TP=-1.5:LRA=11,apad','-t',str(duration+1.5),'-ar','48000','-c:a','aac','-b:a','150k','-movflags','+faststart',str(target)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
 for j in range(math.ceil(24*(duration+1.5))):proc.stdin.write(frame(j/24).tobytes())
if proc.returncode:raise ValueError('encoding failure')
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True)
write(row,[target])

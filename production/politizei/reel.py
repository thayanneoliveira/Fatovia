"""Private issue render from one exact script, cached Algenib audio and timed captions."""
import json,sys,bisect,math,subprocess
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageFont,ImageDraw
from fatovia.muse_package import issue,sha,write
from fatovia.muse_pilot import reel_row, scene_path
from fatovia.narration import payload,STYLE,validate_wav
from fatovia.reel_captions import phrase_groups,timed_captions
from fatovia.reel_art import v,human

day=sys.argv[1]
packet=issue(day)
row=reel_row(packet,sys.argv[2] if len(sys.argv)>2 else '')
multi=sum(x['format']=='reel' for x in packet['pieces'])>1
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
plan=json.loads(scene_path('.',day,row['slug'],multi).read_text())
assert plan['script_sha256']==sha(row['script'].encode())
if day>='2026-12-21' or plan.get('renderer') in ('market-3d','edition-3d','hybrid-2d'):
 from vertical import render
 final=render(row,plan,aligned,groups,fp,duration,out)
 if final:write(row,[final])
 sys.exit()
scenes=plan['scenes']
starts=[aligned[j]['start'] for j,*_ in scenes]
assert starts==sorted(starts) and scenes[0][0]==0
def frame(t):
 a=v.A(Image.new('RGB',(1080,1920),D))
 if t>=duration:
  badge(a,528,890,350);a.text(264,590,'@fato.via',24,L);return a.im
 i=max(0,bisect.bisect_right(starts,t)-1)
 _,tag,title,detail,kind=scenes[i]
 dt=t-starts[i];q=v.ease(dt*2);phase=math.sin(dt*2)
 txt,box,line,cir=a.text,a.box,a.line,a.e
 badge(a,134,180,94)
 txt(111,90,'FATO.VIA',16,C,True,'lm');txt(469,90,plan['reference'],13,T,True,'rm')
 line([(44,131),(476,131)],G,2);line([(44,131),(44+432*t/duration,131)],L,2)
 txt(257,169,tag,15,T)
 ls=v.wrap_cache(title,31,435)
 if len(ls)>3:raise ValueError('title overflow')
 for n,l in enumerate(ls):txt(258,226+n*39+(1-q)*7,l,31,C,2)
 box(50,350,412,249,M,19)
 def phone(x,y):
  box(x-58,y-99,116,198,D,15);box(x-51,y-92,102,182,C,10)
  box(x-18,y-88,36,6,D,3);box(x-16,y+79,32,4,D,2)
 def lock(x,y):
  box(x-31,y-50,62,73,G,27);box(x-20,y-38,40,62,M,17)
  box(x-49,y-14,98,73,D,11);cir(x-8,y+7,16,16,L);box(x-4,y+14,8,23,L,3)
 if kind=='call':
  human(a,145,574,.91,'ff10',0,t)
  x=337;y=476+4*phase;phone(x,y)
  cir(x-29,y-44,58,58,T);txt(x,y-14,'?',32,D)
  for j in range(3):cir(x-25+20*j,y+35+4*math.sin(t*5+j),9,9,G)
 elif kind=='data':
  phone(142,475)
  for j in range(3):
   box(110,424+34*j,64,21,T,4)
   txt(142,434+34*j,['IP','DATA','HORA'][j],11,D)
   box(297,405+47*j,113,38,G,6);cir(310,418+47*j,10,10,L);line([(330,423+47*j),(392,423+47*j)],T,3)
   cir(206+76*((dt*.45+j/3)%1),459,9,9,G)
 elif kind=='lock':
  phone(155,475);lock(342,473+phase*3)
  for j in range(3):box(117+13*(j%2),422+j*36,62,26,[T,L,T][j],8)
 elif kind=='clock':
  cir(158,396,152,152,G);cir(166,404,136,136,C)
  for j in range(12):
   angle=math.pi*j/6;cir(231+57*math.sin(angle),469-57*math.cos(angle),6,6,G)
  line([(234,473),(234,437)],G,6);line([(234,473),(234+52*math.sin(dt),473-52*math.cos(dt))],D,4)
  txt(365,474,('48 h' if tag=='PRAZO PROPOSTO' else 'SOS'),31,D,2)
 elif kind=='decision':
  for j in range(2):
   x=85+j*182;box(x,405,160,142,C,10);txt(x+80,443,['PEDIDO','CONTROLE'][j],14,G)
   if dt>j*.8:
    for k in range(3):line([(x+21,475+k*20),(x+135-k*12,475+k*20)],G,4)
 elif kind=='senate':
  a.poly([(110,430),(256,365),(402,430)],G)
  for j in range(5):box(130+56*j,441,27,87,G,3)
  box(104,536,304,17,D,3)
 elif kind=='audit':
  box(146,372,201,201,C,10)
  for j in range(4):
   box(168,399+42*j,19,19,T,3);line([(203,407+42*j),(318,407+42*j)],G,4)
   if dt>j*.65:line([(168,405+42*j),(176,415+42*j),(190,396+42*j)],D,4)
 else:raise ValueError('unreviewed scene type')
 sub=v.wrap_cache(detail,17,424)
 if len(sub)>2:raise ValueError('detail overflow')
 for j,l in enumerate(sub):txt(256,635+j*26,l,17,L)
 cap=v.wrap_cache(' '.join(groups[max(0,bisect.bisect_right(ts,t)-1)][0]),22,414)
 if len(cap)>3:raise ValueError('caption overflow')
 for j,l in enumerate(cap):txt(256,735+j*30,l,22,C)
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

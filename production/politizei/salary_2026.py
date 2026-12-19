from fatovia.reel_art import v,human
from PIL import Image, ImageFont,ImageDraw
import math,random,json,sys,bisect
from functools import lru_cache
v.S=2
D='#052e26';C='#FFF9EB';L='#D2F382';T='#95CDBD';G='#165644';Y='#F5AC76';M='#D9E9DC'
from os import environ
v.ft=lru_cache(64)(lambda z,b=True:ImageFont.truetype(environ.get('MUSE_FONT_ROOT','/usr/share/fonts/truetype/artifacts')+'/'+('lora/Lora_700Bold.ttf' if b==2 else 'lato/Lato_700Bold.ttf' if b else 'lato/Lato_400Regular.ttf'),round(z*v.S)))
logo=Image.open("assets/fatovia-approved.png").resize((94,94)).convert("RGB")
mask=Image.new("L",logo.size);ImageDraw.Draw(mask).ellipse((0,0,93,93),fill=255)
def ease(x):return v.ease(x)
def frame(t):
 i=bisect.bisect_right(starts,t)-1
 time=t-starts[i];m=ease(time*2.4)
 a=v.A(Image.new('RGB',(1080,1920),D))
 a.im.paste(logo,(84,133),mask)
 txt,box,line,cir=a.text,a.box,a.line,a.e
 txt(109,90,'FATO.VIA',16,C,True,'lm')
 txt(476,90,'19 DEZ 2026',13,T,True,'rm')
 line([(44,131),(476,131)],G,2);line([(44,131),(44+432*t/91,131)],L,2)
 def title(h,s,z=35):
  txt(260,181,h,16,T)
  txt(260,243+(1-m)*10,s,z,C,2)
 def paper(x,y,w,h,col=C):
  box(x+5,y+8,w,h,'#001e18',16);box(x,y,w,h,col,16)
 def check(x,y,q):
  cir(x-16,y-16,32,32,L if q else M)
  if q:line([(x-8,y),(x-2,y+6),(x+9,y-7)],D,3)
 def coin(x,y,r=23):
  cir(x-r,y-r,2*r,2*r,'#C58042');cir(x-r,y-r-4,2*r,2*r,'#FFCD78');txt(x,y-4,'R$',r*.72,D)
 def slip(x,y,w,label,val,color=C):
  paper(x,y,w,110,color);txt(x+22,y+30,label,15,G,True,'lm');txt(x+22,y+75,val,29,D,2,'lm')
 def cal(x,y,mon,label,col):
  paper(x,y,192,226)
  box(x,y,192,50,col,12);txt(x+96,y+25,mon,18,D)
  for j in range(2):box(x+36+j*110,y-12,9,23,G,4)
  for k in range(15):cir(x+27+k%5*31,y+76+k//5*27,10,10,T if k!=7 else G)
  txt(x+96,y+183,label,18,D)
 def ruler(x,y,l):
  box(x,y,l,55,L,6)
  for j in range(int(l/12)):line([(x+7+12*j,y),(x+7+12*j,y+(26 if j%5==0 else 13))],G,2)
 def bars(x,y):
  for j in range(36):box(x+5*j,y,1+(j*7)%4,29,D)
 def actor(x,y,k,role):
  human(a,x,y,k,'af35ac',role,t)
 if i<2:
  txt(257,195,'R$ 122 a mais.',42,L,2);txt(257,259,'Para quem?',48,C,2)
  for k in range(2):
   x=56+219*k; active=k==i
   paper(x,334,192,294,L if k==0 else Y)
   box(x+12,346,168,270,D,13);box(x+70,354,52,6,G,3)
   txt(x+96,399,['SALÁRIO','GUIA DAS'][k],16,C)
   if active:
    q=(time*.61)%1
    y=450+84*(q if k==0 else 1-q)
    coin(x+96,y,24)
   txt(x+96,575,['↓  ENTRA','↑  SAI'][k],19,L if not k else Y)
 elif i==2:
  title('SALÁRIO MÍNIMO','A mesma régua',39)
  ruler(56,464,405)
  for n,(yr,val) in enumerate([('2026','R$ 1.621'),('2027','R$ 1.743')]):
   x=66+211*n;y=337+194*n
   if n and time<4:continue
   paper(x,y,180,106,L if n else C)
   txt(x+90,y+28,yr,16,G);txt(x+90,y+67,val,29,D,2)
  txt(150,594,'+ R$ 122',27,L)
  txt(260,666,'Valor anunciado  •  confira o decreto no DOU',15,T)
 elif i==3:
  title('QUEM GANHA O PISO','Quando entra?',39)
  cal(52,351,'JANEIRO','Trabalho',L)
  if time>2.4:cal(277,351,'FEVEREIRO','Pagamento',Y)
  line([(86,628),(423,628)],T,3);coin(93+327*ease(time/5),628,16)
 elif i==4:
  title('BENEFÍCIOS NO PISO','Um salário mínimo',35)
  box(47,320,420,331,M,18);actor(145,612,1.16,1)
  for j,label in enumerate(['Aposentadoria','Pensão','BPC']):
   if time>=j*.9:
    check(252,402+j*75,True);txt(277,402+j*75,label,18,D,True,'lm')
 elif i==5:
  title('MEI COMUM','O outro lado',43)
  box(50,320,407,345,M,10)
  for j in range(8):
   x=50+51*j;clr=[Y,C][j%2];box(x,320,51,54,clr);cir(x,347,51,51,clr)
  actor(170,637,1.05,2)
  box(250,435,182,160,C,10)
  txt(341,469,'INSS',22,G)
  txt(341,519,'5%',41,D,2)
  txt(341,565,'do mínimo',17,G)
 elif i==6:
  title('DAS DO MEI','Parcela do INSS',39)
  slip(71,317,371,'2026','R$ 81,05')
  if time>4.3:slip(71,446,371,'2027','R$ 87,15',L)
  if time>5.3:txt(260,601,'+ R$ 6,10 por mês',23,L)
  txt(260,654,'Sem ICMS ou ISS da atividade',16,T)
 elif i==7:
  title('CADASTRO ÚNICO','Meio salário mínimo',33)
  paper(57,322,400,301);ruler(80,367,352)
  box(256,367,176,55,M);line([(256,351),(256,448)],D,3)
  txt(256,487,'R$ 871,50',42,D,2);txt(256,539,'por pessoa',22,G)
  txt(256,582,'Referência de baixa renda',17,G)
  if time>7:txt(256,664,'Acima disso, há exceções.',20,L)
 elif i==8:
  title('BOLSA FAMÍLIA','Regras diferentes',36)
  slip(61,319,390,'ENTRADA  /  POR PESSOA','R$ 218')
  if time>5.35:slip(61,453,390,'NOVA REGRA DE PROTEÇÃO','R$ 706 por pessoa',L)
  txt(256,620,'O benefício não sobe',21,C)
  txt(256,650,'junto com o mínimo.',21,T)
 elif i==9:
  title('NA SUA CASA','Onde isso pesa?',38)
  a.poly([(49,415),(254,299),(459,415)],Y)
  box(79,415,350,243,C,4)
  for j,l in enumerate(['Salário','Benefício','Contribuição','Limite de renda']):
   y=457+53*j;check(124,y,time>5.5+j*.8);txt(156,y,l,23,D,True,'lm')
 elif i==10:
  title('NA PRÁTICA','O que conferir',39)
  paper(70,316,375,356)
  for j,l in enumerate(['Decreto no DOU','Holerite','Extrato do INSS','Guia do DAS','Cadastro Único']):
   y=364+j*57;check(110,y,time>[1.1,3.8,4.5,5.3,6.2][j]);txt(144,y,l,21,D,True,'lm')
  bars(140,623)
 else:
  title('SALÁRIO MÍNIMO','Uma só régua',41)
  box(45,323,420,320,M,17)
  for j in range(3):actor(122+j*132,595,1.01,j)
  ruler(56,614,402)
  txt(255,680,'@fato.via',18,T)
 lines=captions[bisect.bisect_right(times,t)-1]
 for j,l in enumerate(lines):txt(254,737+j*33,l,25,L if j else C)
 return a.im
from pathlib import Path
import hashlib
if hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()!="3be12c3add4d0129cd16d7bbfd839081596a3a587f711189f21b360a1b4fa785":raise ValueError("wrong voice proof")
words=json.loads(Path(__file__).with_name("2026-12-19-timing.json").read_text())
starts=[0]+[words[j][0] for j in [18,29,57,77,91,107,129,155,191,213,233]]
cuts=[0,4,9,14,18,25,29,36,41,47,51,57,62,67,74,77,79,83,86,91,98,102,107,113,119,124,129,133,137,141,146,149,155,159,162,168,173,178,182,186,191,196,199,205,208,213,216,221,226,230,233,237,242,247,252,258]
times=[];captions=[]
for j,k in zip(cuts,cuts[1:]):
 s=''.join(a[2] for a in words[j:k]).strip()
 for u,w in [('R$ 2.027','2027'),('R$ 716','R$ 706'),('Olerite','holerite'),('Cadiônico','CadÚnico'),('O meio comum','O MEI comum'),('a INSS','ao INSS'),('empresa apaga','empresa paga'),('contra-cheque','contracheque'),('cadastro único','Cadastro Único')]:s=s.replace(u,w)
 s=s.replace('quanto aumentou. É,','quanto aumentou? É…')
 lines=v.wrap_cache(s,25,392)
 assert len(lines)<=2,lines
 times.append(words[j][0]);captions.append(lines)
if __name__=='__main__':
 if len(sys.argv)>2:
  for i,t in enumerate(starts):frame(t+min(4,((starts+[91])[i+1]-t)*.76)).resize((180,320)).save('/tmp/v%02d.jpg'%i)
  print(starts)
 else:
  for j in range(2185):sys.stdout.buffer.write(frame(j/24).tobytes())

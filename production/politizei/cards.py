from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pathlib import Path
import json,re,fitz
import sys
root=Path(sys.argv[2])
root.mkdir(parents=True,exist_ok=True)
from os import environ
for name,face,file in [('b','lato','700Bold'),('r','lato','400Regular'),('s','lora','700Bold')]:
 path=Path(environ.get("MUSE_FONT_ROOT","/usr/share/fonts/truetype/artifacts"))/face/(face.title()+"_"+file+".ttf")
 if not path.is_file():
  path=Path("/usr/share/fonts/truetype/dejavu")/{"s":"DejaVuSerif-Bold.ttf","b":"DejaVuSans-Bold.ttf","r":"DejaVuSans.ttf"}[name]
 pm.registerFont(TTFont(name,str(path)))
G='#062F26'; C='#FFF8E7'; A='#D0EC7E'; B='#285E50'
ed=json.load(open(sys.argv[1]))
if ed.get("publish_allowed") is not False:raise ValueError("private only")
dated=ed["source_sha256"]=="737551183e3c27d1d19a5a1184336b6bb3db1250a24e003276a2a136c9a85e8e"
names=['Entregadores','SUS','Agua','Orcamento']
kinds=['Trabalho por aplicativo','Saúde reprodutiva','Saneamento','Dinheiro público']
source=['PL 3.683/2024','PL 4.526/2021','PL 1.922/2022','STF   /   PSV 150']
labels=[['Na porta','O impasse','A proposta','O que saiu','As exceções','Como cobrar'],['A espera','A investigação','A proposta','O cuidado','O limite','Como cobrar'],['O pedido','Dois prazos','O acerto','A proteção','O teto social','Como cobrar'],['Exemplo ilustrativo','O custo','A estimativa','A compensação','O contraponto','Como cobrar']]
def ink(col):c.setFillColor(HexColor(col))
def txt(x,y,t,font,size,col):
 ink(col);c.setFont(font,size);c.drawString(x,1350-y,t)
def line(x,y,u,v,col,w=2):
 c.setStrokeColor(HexColor(col));c.setLineWidth(w);c.line(x,1350-y,u,1350-v)
def box(x,y,w,h,col,r=0):
 ink(col);c.roundRect(x,1350-y-h,w,h,r,fill=1,stroke=0)
def circle(x,y,r,col):
 ink(col);c.circle(x,1350-y,r,fill=1,stroke=0)
today=ed["source_sha256"]=="e56c64a52f35571196db6c33191bb10542680915d45b0e6bc728410c4f074dcb"
def clean_text(t):
 t=re.sub(r'(?m)^\s*[—–] +','',t)
 t=t.replace(' —,',',').replace(' — porque',', porque').replace(' — e quem',' E quem').replace('“É só pelo aplicativo” E','“É só pelo aplicativo”. E')
 t=t.replace('virou lei — passou','virou lei. Passou')
 t=t.replace('custo — receita nova','custo, por exemplo, com receita nova ou').replace('ou, corte permanente','ou corte permanente')
 t=t.replace('estimativa — é ela ser','estimativa. É ela ser')
 t=re.sub(r' +[—–] +(?=(?:e|ou|nem|para)\b)',' ',t)
 return re.sub(r' *[—–] *',', ',t)

def actions(t,n):
 if today:
  body=re.split(r' (?:Salve|Envie) ',t,1)[0]
  if n==1:body+='\nPara apoio emocional, ligue 188 (CVV).'
  return body,[
   ['Salve para acompanhar a decisão presidencial.','Compartilhe com quem busca a primeira vaga.'],
   ['Salve para cobrar o andamento do projeto.','Compartilhe com uma família que vive isso.'],
   ['Salve para acompanhar a votação no Senado.','Compartilhe com quem trabalha na limpeza.'],
   ['Salve para cobrar atendimento presencial.','Compartilhe com quem cuida de uma pessoa idosa.']
  ][n]
 reverse=re.search(r'(?is)\b(?:envie|compartilhe)\s+(.+?)\.?\s+(?:e\s+)?(salve para [^.!?]+[.!?]?)(.*)$',t)
 if reverse:
  return (t[:reverse.start()]+reverse[3]).strip(),['Salve'+reverse[2][5:].rstrip('.')+'.','Compartilhe '+reverse[1].rstrip('.')+'.']
 m=re.search(r'(?is)\b(Salve para .+?)(?:\.?\s+(?:e\s+)?)(?:envie|compartilhe)\b(.+)$',t)
 if not m:raise ValueError("closing needs separate save and share copy")
 return t[:m.start()].rstrip(),[m[1].rstrip('.')+'.','Compartilhe'+m[2]]

def action_icon(index,y):
 c.saveState()
 c.setLineJoin(1);c.setLineCap(1)
 points=([(92,-20),(122,-20),(122,19),(107,9),(92,19),(92,-20)] if not index
         else [(86,-6),(128,-21),(116,20),(105,3),(86,-6)])
 for (x1,y1),(x2,y2) in zip(points,points[1:]):
  line(x1,y+y1,x2,y+y2,A,4)
 if index:line(105,y+3,128,y-21,A,4)
 c.restoreState()

def wrap(t,f,z,w=908):
 lines=[]
 for wd in t.split():
  if not lines or pm.stringWidth(lines[-1]+' '+wd,f,z)>w:lines.append(wd)
  else:lines[-1]+=' '+wd
 if len(lines)>1 and len(lines[-1])<9 and len(lines[-2].split())>2:
  head,tail=lines[-2].rsplit(' ',1)
  if pm.stringWidth(tail+' '+lines[-1],f,z)<=w:lines[-2],lines[-1]=head,tail+' '+lines[-1]
 return lines
def footer_reference(reference):
 # Allocate independent horizontal regions for brand, reference and paging.
 # Preserve the complete reference; wrap into at most four measured lines.
 # Content failing the bounds remains private instead of overlapping the dots.
 left,right=290,760
 for z in range(26,21,-1):
  lines=wrap(reference,'b',z,right-left)
  step=z+3
  first=1275-(len(lines)-1)*step/2
  last=1275+(len(lines)-1)*step/2
  if lines and len(lines)<=4 and first-z>=1212 and last+z*.3<=1330 and all(pm.stringWidth(t,'b',z)<=right-left for t in lines):
   return z,lines
 raise ValueError('source footer overflow')

def draw_footer(reference,i,fg,ac):
 line(86,1209,994,1209,ac)
 txt(86,1275,'@fato.via','b',30,fg)
 z,lines=footer_reference(reference)
 step=z+3
 y=1275-(len(lines)-1)*step/2
 for t in lines:
  txt(290,y,t,'b',z,ac);y+=step
 for j in range(7):circle(800+j*31,1266,9 if i==j else 5,ac if i==j else '#8BA491')

def spot(n):
 # Graphic vignettes on the covers
 line(86,1117,994,1117,B,3)
 if n==0:
  for x in (570,864):
   circle(x,1040,77,A);circle(x,1040,57,G);circle(x,1040,14,C)
  for x,y,u,v in [(570,1040,674,912),(674,912,758,1040),(570,1040,758,1040),(758,1040,828,901),(864,1040,828,901),(828,901,774,901),(674,912,646,876),(612,876,685,876)]:line(x,y,u,v,C,12)
  box(398,755,196,179,A,18);box(399,803,195,9,G);box(475,787,48,37,G,7)
 elif n==1:
  box(460,823,455,290,C,28);box(460,851,455,54,A);box(655,796,65,60,C,16)
  for x in (536,632,728,824):
   for y in (961,1040):circle(x,y,18,B)
  circle(824,1040,56,A);line(796,1039,818,1059,G,9);line(818,1059,853,1019,G,9)
 elif n==2:
  box(442,798,362,62,C,18);box(728,813,83,99,C,15);box(426,766,35,128,A,6);box(565,745,38,66,A);box(500,723,168,27,A,10)
  p=c.beginPath();p.moveTo(770,1350-936);p.curveTo(735,1350-996,660,1350-1084,770,1350-1115);p.curveTo(880,1350-1084,805,1350-996,770,1350-936);ink('#8AD9DB');c.drawPath(p,stroke=0,fill=1)
 else:
  box(475,759,275,353,C,6)
  for j in range(6):box(511,801+44*j,[150,193,135][j%3],11,B,2)
  box(700,868,224,247,A,19);box(726,895,173,54,G,4)
  for i in range(3):
   for j in range(3):circle(749+j*62,982+47*i,14,G)
def revise(t):
 return t.replace('*(situação ilustrativa)*','(situação ilustrativa)').replace('Um projeto aprovado na Câmara','Um projeto aprovado na CCJ da Câmara').replace('O projeto segue para o Senado.','O projeto pode seguir ao Senado se não houver recurso ao Plenário da Câmara.').replace('Agora, é o Senado votar.','Sem recurso na Câmara, cabe ao Senado votar.').replace('O STF fechou esse entendimento numa súmula vinculante — uma regra de interpretação que juízes e a administração pública terão de seguir.','O STF aprovou uma proposta de súmula vinculante. O efeito sobre a Justiça e a administração pública depende da publicação oficial.').replace('A súmula não proíbe gastar','O texto não proíbe gastar').replace('Ela proíbe aprovar','Ele proíbe aprovar').replace('Mas não podia usar','Mas nem sempre pode usar').replace('O substitutivo manteve só água e banheiro.', 'Dessa lista, ficaram água e banheiro.').replace('O custo aparece depois, espalhado','O custo pode aparecer depois, espalhado')
def render(n,row):
 global c
 if row["problems"]:raise ValueError(str(row["problems"]))
 if not re.fullmatch(r"[A-Za-z0-9_-]+",names[n]) or names.count(names[n])!=1:raise ValueError("invalid slug")
 path=root/names[n];path.mkdir(exist_ok=True)
 pdf=path/(names[n]+'.pdf');c=Canvas(str(pdf),pagesize=(1080,1350));c.setTitle(kinds[n]+' • FatoVia')
 for i,raw in enumerate(row['cards']):
  t=clean_text(revise(raw) if dated else raw)
  calls=[]
  if i==6:
   t,calls=actions(t,n)
   if not dated and (not calls[0].startswith('Salve para ') or not calls[1].startswith('Compartilhe ')):
    raise ValueError('invalid closing')
   if dated:
    calls[1]=['Compartilhe com quem faz ou recebe entregas.','Compartilhe em particular com quem precisa.','Compartilhe com quem depende da tarifa social.','Compartilhe com quem cobra transparência.'][n]
  dark=i in (0,6);bg=G if dark else C;fg=C if dark else G;ac=A if dark else B
  box(0,0,1080,1350,bg)
  c.drawImage('assets/fatovia-approved.png',82,1190,96,96,mask='auto')
  txt(203,123,kinds[n].upper(),'b',28,fg)
  txt(906,123,f'0{i+1} / 07','b',26,fg)
  line(86,190,994,190,ac)
  if i==0 and not dated:
   lead,_,tail=t.partition('\n')
   for z in range(51,37,-1):
    hz=int(z*1.48)
    h=wrap(lead,'s',hz)
    lines=wrap(tail,'r',z)
    height=len(h)*hz*1.18+len(lines)*z*1.24+53
    if height<840:break
   if height>850:raise ValueError("cover text overflow")
   y=235+(840-height)*.35
   for l in h:
    y+=hz*1.18;txt(86,y,l,'s',hz,C)
   y+=53
   for l in lines:
    y+=z*1.24;txt(86,y,l,'r',z,A)
   txt(86,1147,'Deslize para continuar →','b',31,C)
  elif i==0:
   title,*rest=t.split('\n\n')
   for z in range(88,61,-2):
    ls=wrap(title,'s',z)
    if len(ls)*z*1.2+(150 if rest else 0)<462:break
   y=259
   if len(ls)*z*1.2+(150 if rest else 0)>=462:raise ValueError('cover overflow')
   for j,l in enumerate(ls):
    y+=z*1.19;txt(86,y,l,'s',z,ac if j==len(ls)-1 else fg)
   if rest:
    for l in wrap(rest[0],'r',46):
     y+=63;txt(86,y+19,l,'r',46,fg)
   if dated:spot(n)
   else:txt(86,1020,'Deslize para continuar →','b',35,A)
  else:
   txt(86,263,labels[n][i-1].upper(),'b',30,ac)
   t=t.replace('\n\n','\n')
   lead,sep,tail=t.partition('\n')
   if len(lead)>137:
    m=re.search(r'[.!?] ',lead)
    if m:lead,tail=lead[:m.start()+1],lead[m.end():]+'\n'+tail
   for z in range(53,37,-1):
    hz=int(1.29*z)
    h=wrap(lead,'s',hz)
    ps=[wrap(p,'r',z) for p in tail.splitlines() if p.strip()]
    height=len(h)*hz*1.2+sum(len(lines)*z*1.25+34 for lines in ps)
    az=min(z,39)
    blocks=[wrap(call,'b',az,840) for call in calls]
    height+=sum(31+len(block)*az*1.22 for block in blocks)
    if height<=857:break
   if height>865:raise ValueError('text overflow')
   y=302+(850-height)*.28
   for l in h:
    y+=hz*1.2;txt(86,y,l,'s',hz,fg)
   for j,ls in enumerate(ps):
    y+=34
    for l in ls:
     y+=z*1.25;txt(86,y,l,'r',z,fg)
   for j,block in enumerate(blocks):
    y+=31
    action_icon(j,y+az*.87)
    for l in block:
     y+=az*1.22;txt(154,y,l,'b',az,ac)
   if y>=1180:raise ValueError('footer overlap')
  draw_footer(source[n],i,fg,ac)
  c.showPage()
 c.save()
 doc=fitz.open(pdf)
 for i,page in enumerate(doc):
  page.get_pixmap().save(path/f'{i+1:02}.jpg',jpg_quality=94)
 print(names[n],len(doc))

rows=[row for row in ed["pieces"] if row["format"]=="carousel"]
if not dated:
 names=[r.get("slug",f"carousel-{n+1}") for n,r in enumerate(rows)]
 kinds=[r.get("section","Política no cotidiano") for r in rows]
 source=[r.get("reference",ed["date"]) for r in rows]
 labels=[["Contexto","Em detalhe","Entenda","Na prática","O que observar","Como cobrar"]]*len(rows)
if today:
 names=['Aprendiz','Autismo','Garis','Atendimento']
 kinds=['Primeiro emprego','Saúde mental','Limpeza urbana','Pessoa idosa']
 source=['PL 6.461/2019','PL 5.538/2026','PL 7.687/2017','PL 1.159/2026']
result=[]
for n,row in enumerate(rows):
 try:
  render(n,row)
  result.append({"piece":row["name"],"status":"private_preview","publish_allowed":False})
 except Exception as error:
  result.append({"piece":row["name"],"status":"needs_layout_review","reason":str(error),"publish_allowed":False})
(root/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))

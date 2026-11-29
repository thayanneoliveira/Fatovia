"""Dedicated visual beats for rare earths. Procedural animation, no stock media."""
import math
from PIL import Image
from .v5_legacy import visual_base as v
D,C,G,Y=v.D,v.C,v.G,v.Y
R="#b76751";T="#83b6a0";B="#537e8b"
def scene(plan,i,t):
    a=v.A(Image.new("RGB",(1620,2880),D));q=v.ease(t/1.8)
    def label(s,y=220,z=26):a.text(270,y,s,z,C)
    def arrow(x,y,x2,y2):
        a.line([(x,y),(x2,y2)],Y,4);angle=math.atan2(y2-y,x2-x)
        a.poly([(x2,y2),(x2-14*math.cos(angle-.5),y2-14*math.sin(angle-.5)),(x2-14*math.cos(angle+.5),y2-14*math.sin(angle+.5))],Y)
    def ore(x,y,k=1):
        a.poly([(x-55*k,y+28*k),(x-37*k,y-20*k),(x+5*k,y-48*k),(x+54*k,y-12*k),(x+62*k,y+31*k),(x+2*k,y+45*k)],"#967b61")
        a.poly([(x-36*k,y-20*k),(x+5*k,y-48*k),(x+17*k,y+8*k)],Y)
        a.poly([(x+17*k,y+8*k),(x+54*k,y-12*k),(x+62*k,y+31*k)],"#bc9b71")
    def magnet(x,y,k=1):
        a.box(x-48*k,y-54*k,96*k,110*k,R,16*k)
        a.box(x-20*k,y-60*k,40*k,79*k,D,5*k)
        a.box(x-48*k,y-54*k,28*k,25*k,C,4*k);a.box(x+20*k,y-54*k,28*k,25*k,T,4*k)
    def phone(x,y,k=1):
        a.box(x-67*k,y-117*k,134*k,234*k,"#141d20",20*k,T)
        a.box(x-58*k,y-100*k,116*k,194*k,B,12*k)
        a.e(x-12*k,y+98*k,24*k,7*k,T)
        for j in range(3):a.box(x-42*k+j*32*k,y-75*k,22*k,22*k,[Y,T,C][j],5*k)
    def factory(x,y,k=1):
        a.box(x-81*k,y-72*k,162*k,110*k,B,4*k)
        a.poly([(x-81*k,y-72*k),(x-40*k,y-115*k),(x-40*k,y-72*k),(x+4*k,y-115*k),(x+4*k,y-72*k),(x+45*k,y-115*k),(x+45*k,y-72*k)],T)
        for j in range(3):a.box(x-65*k+j*48*k,y-36*k,27*k,28*k,C,3*k)
        a.box(x+46*k,y-154*k,21*k,81*k,R)
    def ship(x,y,k=1):
        a.poly([(x-95*k,y),(x+95*k,y),(x+62*k,y+34*k),(x-64*k,y+34*k)],B)
        for j in range(3):a.box(x-66*k+j*43*k,y-36*k,39*k,34*k,[R,T,Y][j],3*k)
        a.line([(x-115*k,y+45*k),(x+115*k,y+45*k)],T,3)
    if i==0:
        label("O QUE SEU CELULAR ESCONDE?")
        phone(270,475,1.7);a.e(270+70*q,400,22,22,Y)
    elif i==1:
        label("TERRAS RARAS")
        phone(100,450,.65);magnet(270,455,.9)
        a.line([(430,510),(430,378)],C,6)
        for j in range(3):
            ang=t*.8+j*2*math.pi/3;a.line([(430,378),(430+70*math.cos(ang),378+70*math.sin(ang))],T,9)
    elif i==2:
        label("POTENCIAL DO BRASIL")
        for j in range(5):a.poly([(0,325+j*62),(540,340+j*62),(540,403+j*62),(0,387+j*62)],["#5f725a","#978763","#8a674e","#614b42","#473c33"][j])
        for j in range(5):ore(88+j*89,490+12*math.sin(j),.55+q*.08)
    elif i==3:
        label("MATÉRIA-PRIMA → PRODUTO")
        for j in range(3):a.e(65+j*42,370+j*8,50,92,"#a9744a")
        arrow(200,434,315,434)
        for j in range(3):
            for k in range(3):a.box(335+j*44,365+k*47,39,42,"#9d6b4e",4)
        a.text(270,580,"CACAU E CHOCOLATE",23,Y)
    elif i==4:
        label("DA MINA AO ÍMÃ")
        ore(85,440,.8);factory(270,460,.75);magnet(455,440,.8)
        arrow(150,440,205,440);arrow(335,440,390,440)
        for x,s in [(85,"MINA"),(270,"INDÚSTRIA"),(455,"ÍMÃ")]:a.text(x,590,s,20,C)
    elif i in (5,6):
        label("BRASIL · 2025")
        ship(270+(q-.5)*85,450,1.4)
        a.text(270,320,"US$ 14,9 mi" if i==5 else "US$ 30,6 mi",48,Y)
        label("CONCENTRADOS EXPORTADOS" if i==5 else "TRANSFORMADOS IMPORTADOS",590,21)
        arrow(105 if i==5 else 435,650,435 if i==5 else 105,650)
    elif i==7:
        label("ÍMÃS PERMANENTES SINTERIZADOS",220,20)
        a.text(270,340,"94%",95,Y)
        a.box(55,425,430,30,"#47665b",10);a.box(55,425,max(1,404*q),30,Y,10)
        label("CHINA · 2024",510,26);label("Fonte: IEA",575,18)
    elif i==8:
        label("POLÍTICA NACIONAL")
        a.box(115,320,310,285,C,14);a.text(270,380,"LEI 15.506",34,D)
        for j in range(4):a.line([(150,440+j*30),(390-j*12,440+j*30)],B,3)
        a.tag(270,625,"SETEMBRO DE 2026")
    elif i==9:
        label("DOIS CAMINHOS")
        ship(135,435,.85);factory(405,455,.85)
        a.text(135,560,"EXPORTAR",24,Y);a.text(405,560,"INDUSTRIALIZAR",22,Y)
        a.line([(270,320),(270,610)],T,2)
    elif i==10:
        label("PARCERIAS")
        factory(125,435,.9);factory(415,435,.9);arrow(205,435,335,435);arrow(335,485,205,485)
        a.text(270,580,"TECNOLOGIA + PROCESSAMENTO",19,Y)
    elif i==11:
        label("QUANTO VALOR FICA AQUI?")
        ore(100,455,.8);factory(270,465,.75);magnet(445,455,.8)
        arrow(160,455,205,455);arrow(335,455,385,455)
        a.text(270,600,"EXPORTAR · TRANSFORMAR · COMBINAR",18,Y)
    return a.im.resize((1080,1920),Image.Resampling.LANCZOS)

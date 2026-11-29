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
    def strata():
        # Identical y coordinates on both edges; never animate horizon or ground.
        for j,col in enumerate(("#5f725a","#978763","#8a674e","#614b42","#473c33")):
            a.box(0,330+j*62,540,62,col)
        for j in range(5):ore(85+j*91,490,.52)
    def landscape():
        a.poly([(0,330),(0,300),(85,272),(168,306),(260,270),(355,298),(460,265),(540,296),(540,330)],"#315847")
        a.line([(0,330),(540,330)],T,3)
        for x in (55,155,450,510):
            a.box(x,298,4,32,"#896d50");a.e(x-12,275,28,30,"#719783")
        # Excavator silhouette with stationary base and moving arm.
        a.box(320,302,84,22,B,10);a.e(333,308,16,12,D);a.e(372,308,16,12,D)
        a.box(338,275,40,27,Y,3);a.box(349,279,21,15,B,2)
        a.line([(373,283),(403,253),(430,284+6*math.sin(t*1.4))],Y,7)
        a.poly([(420,284+6*math.sin(t*1.4)),(445,280+6*math.sin(t*1.4)),(442,299+6*math.sin(t*1.4)),(421,297+6*math.sin(t*1.4))],Y)
    def globe(x,y):
        a.e(x-100,y-100,200,200,B)
        a.e(x-95,y-95,190,190,"#315b61")
        for d in (-48,0,48):a.line([(x-82,y+d),(x+82,y+d)],T,2)
        a.line([(x,y-98),(x,y+98)],T,2)
        a.poly([(x-70,y-40),(x-21,y-67),(x+8,y-25),(x-10,y+10),(x-36,y+64),(x-60,y+9)],"#86ac85")
        a.poly([(x+17,y-44),(x+71,y-55),(x+86,y-8),(x+43,y+9),(x+22,y+49),(x+9,y+5)],"#86ac85")
    def cocoa(x,y):
        a.e(x-36,y-61,72,122,"#a9744a")
        for k in (-18,0,18):a.line([(x+k*.45,y-51),(x+k,y),(x+k*.45,y+51)],"#dcaa69",3)
        a.e(x-27,y-70,42,19,"#83a96e")
    def chocolate(x,y):
        a.box(x-61,y-70,122,140,"#815339",7)
        for j in range(3):
            for k in range(3):a.box(x-54+j*37,y-62+k*43,32,38,"#b88359",4)
    def turbine(x,y,k=1):
        a.line([(x,y+70*k),(x,y-45*k)],C,6*k)
        for j in range(3):
            angle=t*.8+j*2*math.pi/3
            a.line([(x,y-45*k),(x+58*k*math.cos(angle),y-45*k+58*k*math.sin(angle))],T,7*k)
        a.e(x-6*k,y-51*k,12*k,12*k,Y)
    def motor(x,y):
        a.box(x-51,y-36,102,72,B,10)
        for j in range(6):a.line([(x-37+j*14,y-26),(x-37+j*14,y+26)],T,3)
        a.box(x+50,y-8,28,16,C,4);a.box(x-38,y+36,76,9,Y,3)
    def money(x,y):
        for j in range(3):a.e(x-28,y-12-j*10,56,23,"#ad7e3e");a.e(x-28,y-16-j*10,56,19,Y)
    if plan.get("art_profile")=="minerals_story_v2":
        k=plan["shots"][i]["kind"]
        if k=="phone_story":
            label("O QUE SEU CELULAR ESCONDE?",205,25)
            phone(245,430,1.45)
            a.e(356,330,96,96,"#315b4c");magnet(404,377,.62)
            arrow(315,382,354,378)
            a.tag(270,628,"DO SUBSOLO À TECNOLOGIA",z=17)
        elif k=="global_market":
            label("UMA DISPUTA GLOBAL")
            globe(270,430)
            for x,y,s in [(80,325,"BRASIL"),(460,325,"CHINA"),(270,595,"MERCADO MUNDIAL")]:
                a.tag(x,y,s,z=15)
            ore(88,465,.65);factory(454,480,.55);arrow(132,410,165,410);arrow(375,410,410,410)
        elif k=="applications":
            label("TERRAS RARAS NO COTIDIANO")
            for x,y in [(135,355),(405,355),(135,550),(405,550)]:a.box(x-103,y-81,206,158,"#20463c",12)
            phone(135,343,.5);motor(405,344);turbine(135,537,.68)
            a.e(365,500,80,80,B);a.line([(405,540),(405+32*math.cos(t),540+32*math.sin(t))],Y,4)
            for x,y,s in [(135,410,"CELULAR"),(405,410,"MOTOR"),(135,605,"ENERGIA"),(405,605,"DEFESA")]:a.text(x,y,s,17,C)
        elif k=="deposit_level":
            label("POTENCIAL DO BRASIL")
            landscape();strata()
            a.tag(270,690,"TER O MINÉRIO ≠ DOMINAR A TECNOLOGIA",z=14)
        elif k=="cocoa_trade":
            label("IMAGINE VENDER CACAU")
            cocoa(100,415);ship(270,444,.7);chocolate(440,415)
            arrow(151,415,204,415);arrow(336,415,381,415)
            a.text(100,533,"CACAU",21,C);a.text(440,533,"CHOCOLATE",20,C)
            a.line([(440,585),(100,585)],T,3);arrow(160,585,100,585)
            a.text(270,633,"O PRODUTO VOLTA TRANSFORMADO",17,Y)
        elif k=="value_capture":
            label("ONDE O VALOR É CRIADO?")
            cocoa(103,428);factory(270,447,.65);chocolate(437,428)
            arrow(155,428,205,428);arrow(335,428,382,428)
            money(270,585);a.text(270,642,"VALOR DA TRANSFORMAÇÃO",19,Y)
        elif k=="brazil_china":
            label("RESERVAS E INDÚSTRIA")
            a.box(30,286,230,330,"#254b3d",12);a.box(280,286,230,330,"#324c49",12)
            a.tag(145,322,"BRASIL",z=18);a.tag(395,322,"CHINA",z=18)
            ore(145,442,1.2);factory(395,460,.9);magnet(395,552,.48)
            a.text(145,560,"RESERVAS",20,C);a.text(395,596,"PROCESSAMENTO",16,C)
        elif k=="magnets_industry":
            label("TECNOLOGIA DE MAIOR VALOR")
            magnet(270,405,1.35);motor(112,530);turbine(430,510,.8)
            a.line([(170,472),(220,435)],T,3);a.line([(320,435),(377,472)],T,3)
            a.tag(270,655,"ÍMÃS PERMANENTES",z=19)
        elif k=="processing_chain":
            label("NÃO BASTA EXTRAIR")
            for x in (80,208,338,466):a.box(x-58,313,116,242,"#23473d",8)
            ore(80,423,.65);a.box(174,387,68,75,B,5);a.e(186,399,44,34,T)
            factory(338,442,.57);magnet(466,421,.65)
            for x,s in [(80,"EXTRAIR"),(208,"PROCESSAR"),(338,"INDÚSTRIA"),(466,"TECNOLOGIA")]:a.text(x,522,s,13,C)
            for x in (137,265,395):arrow(x,585,x+21,585)
            a.tag(270,655,"PESQUISA + CAPITAL + CONHECIMENTO",z=14)
        elif k=="strategy":
            label("MAIS QUE MINERAÇÃO")
            for x,y,s in [(140,350,"INDÚSTRIA"),(400,350,"INOVAÇÃO"),(140,550,"SOBERANIA"),(400,550,"ECONOMIA")]:
                a.box(x-103,y-76,206,152,"#244a3e",12);a.text(x,y+50,s,17,C)
            factory(140,335,.42);a.e(374,295,52,52,Y);a.line([(400,305),(400,340)],D,3)
            a.poly([(140,492),(176,512),(164,552),(140,567),(116,552),(104,512)],T)
            money(400,532)
        elif k=="economic_choice":
            label("QUAL VALOR FICA NO BRASIL?")
            ore(270,326,.8);arrow(250,385,132,445);arrow(290,385,408,445)
            ship(132,510,.8);factory(408,520,.7)
            a.text(132,615,"MATÉRIA-PRIMA",18,C);a.text(408,615,"TECNOLOGIA",19,C)
        elif k=="closing_choice":
            label("QUAL ESTRATÉGIA VOCÊ ESCOLHERIA?",205,21)
            for j,(s,fn) in enumerate([("EXPORTAR",lambda x:ship(x,425,.58)),("INDUSTRIALIZAR",lambda x:factory(x,438,.48)),("COMBINAR",lambda x:magnet(x,425,.7))]):
                x=97+j*173;a.box(x-76,320,152,220,"#244a3e",10);fn(x);a.text(x,511,s,14,C)
            a.text(270,615,"O VALOR DA TRANSFORMAÇÃO",20,Y)
        else:raise ValueError("unknown locked mineral story scene")
        return a.im.resize((1080,1920),Image.Resampling.LANCZOS)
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
        landscape();strata()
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

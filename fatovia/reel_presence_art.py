"""Non-graphic visual sequence for the approved PL 6095 script."""
import math
from PIL import Image
from .v5_legacy import visual_base as v

def scene(plan,i,t):
    a=v.A(Image.new("RGB",(1620,2880),"#142f29"))
    q=v.ease(t/1.5); wave=math.sin(t*2.4)
    ink,cream,mint,gold="#183930",v.C,"#9ac7b3",v.Y
    a.text(270,110,"FATOVIA  •  ENTENDA A PROPOSTA",15,mint)
    a.line([(55,143),(485,143)],"#466f61",2)
    for n in range(12):
        a.box(57+n*36,671,26,4,gold if n==i else "#486f61",2)
    def label(text,y=211,size=30):
        a.text(270,y,text,size,cream)
    def icon(x,y,k=1):
        a.box(x-39*k,y-22*k,64*k,44*k,cream,9*k)
        a.poly([(x+16*k,y-12*k),(x+39*k,y-25*k),(x+39*k,y+25*k),(x+16*k,y+12*k)],cream)
    def phone(cx,cy,k=1):
        a.box(cx-76*k,cy-120*k,152*k,240*k,"#0b2320",23*k,mint)
        a.box(cx-62*k,cy-101*k,124*k,191*k,"#426f64",12*k)
        icon(cx,cy-11*k,.70*k)
        a.box(cx-20*k,cy+103*k,40*k,4*k,mint,2*k)
    def paper(cx,cy,header,lines):
        a.box(cx-157,cy-91,314,237,cream,12)
        a.box(cx-142,cy-75,284,44,ink,9)
        a.text(cx,cy-53,header,20,cream)
        for j,l in enumerate(lines):
            a.text(cx,cy-3+j*41,l,17,ink)
    def option(cx,cy,title,sub,active):
        a.box(cx-102,cy-73,204,152,"#497b6b" if active else "#315649",12,mint)
        a.text(cx,cy-20,title,21,cream)
        a.text(cx,cy+30,sub,15,mint)
    if i<=2:
        label(("Uma chamada de vídeo","Do outro lado da tela","A distância muda a pena?")[i])
        phone(270,442+8*wave,1.2)
        for j in range(3):
            r=14+j*13+q*15
            a.line([(132-r,415+r),(132,415),(132-r,415-r)],mint,3)
            a.line([(408+r,415+r),(408,415),(408+r,415-r)],mint,3)
    elif i==3 or i==4:
        label("O que o projeto propõe")
        paper(270,390+8*(1-q),plan["source"]["title"],["Lesão corporal","Em contextos específicos","Homicídio intencional"])
        a.tag(270,587,"Ainda em tramitação",ink,gold,19)
    elif i in (5,6):
        label("Quem pode estar presente?")
        option(153,423,"No local","presença física",i==5)
        option(387,423,"Por vídeo","presença virtual",i==6)
        a.line([(153,509),(270,575),(387,509)],mint,4)
        a.e(261,557+14*wave,18,18,gold)
        a.text(270,608,"Inclui pessoas com menos de 14 anos",19,cream)
    elif i in (7,8,9):
        label("E no feminicídio?")
        paper(270,393+8*(1-q),"Aumento de pena",["Já existe para alguns casos","O projeto amplia a lista"])
        a.tag(270,587,"Mudança ainda não vigente",ink,gold,18)
    else:
        label("O que precisa ser verificado?")
        option(153,434,"O que viu","verificar a presença",i==10)
        option(387,434,"Privacidade","evitar exposição",i==11)
        a.line([(153,521),(270,584),(387,521)],mint,4)
        a.e(261,569+13*wave,18,18,gold)
    return a.im.resize((1080,1920),Image.Resampling.LANCZOS)

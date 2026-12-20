"""Episode-specific procedural art; no imported legacy character or scene functions."""
import math, random
from PIL import Image
from .v5_legacy import visual_base as v
v.W,v.H,v.S=1620,2880,3
D,C,G,Y=v.D,v.C,v.G,v.Y
PROPS={"economia":"money","saude":"health","educacao":"book","seguranca":"shield","ambiente":"leaf","tecnologia":"screen","infraestrutura":"transport"}
PALETTES=[("#c6d9cf","#355d68","#bb6e4e"),("#e6d4b2","#376959","#a05a69"),("#d9d7ea","#4d597f","#ad7543"),("#d3e4be","#4e6750","#8c5c8d")]
def prop(a,x,y,k,kind,t):
    a.e(x-60*k,y+45*k,120*k,15*k,"#a4b4a2")
    if kind=="money":
        for j in range(3):a.box(x-64*k+j*10*k,y-39*k-j*12*k,105*k,57*k,"#7ca98c",5*k);a.text(x-12*k+j*10*k,y-10*k-j*12*k,"R$",17*k,D)
    elif kind=="health":
        a.box(x-53*k,y-60*k,106*k,108*k,"#f3e9d3",9*k);a.box(x-10*k,y-39*k,20*k,66*k,"#b95a57",3*k);a.box(x-32*k,y-15*k,64*k,20*k,"#b95a57",3*k)
    elif kind=="book":
        a.poly([(x-67*k,y-42*k),(x,y-26*k),(x+67*k,y-42*k),(x+67*k,y+45*k),(x,y+30*k),(x-67*k,y+45*k)],"#e0b36b")
        a.line([(x,y-26*k),(x,y+30*k)],D,3*k)
        for s in (-1,1):
            for j in range(3):a.line([(x+s*12*k,y-12*k+j*16*k),(x+s*54*k,y-22*k+j*16*k)],D,2*k)
    elif kind=="shield":
        a.poly([(x-53*k,y-50*k),(x+53*k,y-50*k),(x+46*k,y+15*k),(x,y+55*k),(x-46*k,y+15*k)],"#547a85");a.line([(x-20*k,y),(x-6*k,y+15*k),(x+22*k,y-18*k)],C,5*k)
    elif kind=="leaf":
        a.e(x-50*k,y-48*k,100*k,88*k,"#6a9c67");a.line([(x-38*k,y+35*k),(x+35*k,y-29*k)],D,4*k)
    elif kind=="screen":
        a.box(x-66*k,y-47*k,132*k,88*k,D,8*k);a.box(x-56*k,y-37*k,112*k,64*k,"#a0d0c1",4*k);a.box(x-20*k,y+41*k,40*k,12*k,D,3*k);a.e(x-4*k+math.sin(t)*30*k,y-8*k,8*k,8*k,G)
    else:
        a.box(x-67*k,y-32*k,134*k,65*k,"#547a85",10*k)
        for j in range(3):a.box(x-54*k+j*38*k,y-23*k,29*k,23*k,C,3*k)
        for s in (-1,1):a.e(x+s*40*k-11*k,y+23*k,22*k,22*k,D)
def human(a,x,y,k,seed,role,t,walk=False,*,reach=None):
    rng=random.Random(seed+str(role))
    skin=rng.choice(["#92563b","#c68d66","#e1b18b","#734b36"]);hair=rng.choice(["#2f2926","#624334","#9d9b92"]);shirt=rng.choice(["#a55250","#365c80","#56826b","#c49a4f","#795f88"])
    h=rng.randrange(3)
    step=math.sin(t*5)*11 if walk else 0
    a.e(x-45*k,y-4*k,90*k,11*k,"#7f9c8e")
    def dot(u,w,r,b,color):
        a.e(x+(u-r)*k,y+(w-b)*k,2*r*k,2*b*k,color)
    def stroke(points,color,width):
        a.line([(x+u*k,y+w*k) for u,w in points],color,width*k)
    for side in (-1,1):
        foot=side*(17+step)
        lift=abs(step)*.34 if step*side>0 else 0
        stroke([(side*13,-78),(side*16+step*.5,-44),(foot,-8-lift)],D,18)
        a.box(x+(foot-10)*k,y-(12+lift)*k,24*k,13*k,C,5*k)
        stroke([(foot-9,-1-lift),(foot+13,-1-lift)],"#384b49",2)
    if h==0:dot(0,-169,31,44,hair)
    if h==1:
        for j in range(7):
            dot((j-3)*8,-197+abs(j-3)*3,11,14,hair)
    stroke([(0,-164),(0,-137)],skin,18)
    for side in (-1,1):
        wrist=side*36-step
        elbow=side*43-step*.5
        if side==1 and reach is not None:
            ru,rw=(reach[0]-x)/k,(reach[1]-y)/k
            eu=24+(ru-24)*.46
            ew=-137+(rw+137)*.46+10
            stroke([(24,-137),(eu,ew),(ru,rw)],skin,11)
            dot(eu,ew,5.5,5.5,skin)
            dot(ru,rw,7,7,skin)
            stroke([(24,-137),(24+(eu-24)*.76,-137+(ew+137)*.76)],shirt,17)
            dot(24,-137,9,9,shirt)
        else:
            stroke([(elbow,-111),(wrist,-87)],skin,11)
            dot(wrist,-86,6.5,8,skin)
            stroke([(side*24,-137),(elbow,-108)],shirt,17)
            dot(side*24,-137,9,9,shirt)
            stroke([(elbow-side*9,-106),(elbow+side*6,-114)],C,3)
    a.box(x-31*k,y-146*k,62*k,80*k,shirt,12*k)
    for side in (-1,1):
        a.poly([(x+side*u*k,y+w*k) for u,w in [(0,-142),(14,-148),(20,-139),(9,-130)]],C)
    stroke([(0,-140),(0,-68)],D,.8)
    for j in range(4):dot(3,-124+14*j,1.3,1.3,C)
    stroke([(10,-115),(23,-115)],C,2)
    for side in (-1,1):dot(side*24,-178,5,7,skin)
    dot(0,-181,25,28,skin)
    if h==1:
        for j in range(6):dot((j-2.5)*8,-202+abs(j-2.5)*1.4,8,8,hair)
    else:
        dot(-5,-203,20,8,hair)
        dot(16,-201,9,8,hair)
        dot(-22,-195,4,9,hair)
        if h==0:dot(14,-214,12,11,hair)
    blink=(t+role*.6)%3.1<.11
    for side in (-1,1):
        u=side*10
        stroke([(u-4,-187),(u,-188),(u+4,-187)],hair,1.7)
        if blink:stroke([(u-3,-181),(u+3,-181)],D,1.7)
        else:
            dot(u,-181,3.6,3.7,C)
            dot(u+.6,-181,2.3,2.9,"#231e20")
            dot(u+1,-182,.65,.65,C)
    stroke([(0,-179),(-1,-174),(2,-174)],"#623e33",1.2)
    stroke([(-6,-168),(-2,-166),(3,-166),(6,-168)],"#482831",1.7)

def interior(a,accent,t):
    # Window, skyline, shelves and a plant stay behind the actors.
    a.box(0,548,540,412,"#aec2ac")
    a.box(0,536,540,12,C)
    a.box(24,202,214,270,C,9)
    a.box(35,214,192,246,"#9cc9d0")
    a.e(58,244,51,51,"#ffe4a0")
    for j in range(5):
        top=318+(j*37)%80
        a.box(35+39*j,top,36,460-top,"#719592")
        for row in range(3):
            for col in range(2):a.box(41+39*j+col*14,top+10+row*17,7,10,C)
    a.box(126,214,8,246,C)
    a.box(34,332,194,7,C)
    a.box(15,465,231,10,accent,3)
    for j in range(8):
        height=35+j*9%30
        a.box(331+j*17,302-height,14,height,[G,C,Y,"#ae5944"][j%4],2)
        a.box(333+j*17,289,10,3,"#a4b7ac")
    a.box(310,302,186,10,accent,3)
    for j in range(5):
        u=66+(j-2)*15+math.sin(t+j)*2
        w=552-abs(j-2)*(-12)
        a.line([(66,615),(u,w)],G,3)
        a.e(u-10,w-28,20,37,[G,"#57866b"][j%2])
    a.box(43,600,46,58,"#af6148",8)
    a.box(38,596,56,12,"#d78d63",4)

def document(a,x,y,w,h,title,seed):
    a.box(x+7,y+9,w,h,"#a4b4a2",8);a.box(x,y,w,h,C,8);a.box(x,y,w,50,G,8);a.text(x+w/2,y+25,title,19,C)
    for j in range(5):a.line([(x+20,y+78+j*33),(x+w-20-(j%3)*20,y+78+j*33)],"#b0baad",3)
SCENE_INDEX={name:i for i,name in enumerate(("human_hook","context_detail","street","document","document_detail","mechanism","mechanism_detail","people","tradeoff","comparison","questions","reflection"))}
def scene_index(plan,i):
    from .adaptive_contract import adaptive
    return SCENE_INDEX[plan["shots"][i]["kind"]] if adaptive(plan) or plan.get("manuscript_origin")=="politizei" else i


# Procedural, non-graphic visuals with fixed copy and no external assets.
# These IDs are a safe, optional vocabulary; unrecognized prose cannot select
# arbitrary code, external media, render-time claims, or labels.
INTENT_KINDS=frozenset({"video_call","presence_comparison","privacy"})
def intent_kind(intent):
    if not isinstance(intent,str):
        return None
    from .reel_numbers import plain
    description=plain(intent.split(" | unidade ",1)[0]).strip()
    prefix=description.partition(":")
    if prefix[0]=="intent":
        return prefix[2].split(maxsplit=1)[0] if prefix[2].strip() and prefix[2].split(maxsplit=1)[0] in INTENT_KINDS else None
    # Legacy plans bind visual direction as natural-language descriptions.
    # Derive only high-signal combinations from the existing structured plan.
    if description.startswith(("quadro ","diagrama ","comparacao ")) and "presenca" in description and ("video" in description or "virtual" in description):
        return "presence_comparison"
    if description.startswith(("celular ","telefone ","smartphone ")) and "chamada" in description and "video" in description:
        return "video_call"
    if description.startswith(("tela ","quadro ","icone ")) and "privacidade" in description and ("protecao" in description or "proteger" in description):
        return "privacy"
    return None

class VisualIntentError(ValueError):
    def __init__(self,index,reason,next_action):
        super().__init__("Visual intent failed at shot "+str(index)+": "+reason)
        self.diagnostic={"stage":"visual_render","shot":index,"reason_code":reason,
                         "next_action":next_action,"external_calls":0,"publication_authorized":False}

def intent_scene(kind,t):
    a=v.A(Image.new("RGB",(1620,2880),D))
    mint="#9ac7b3";panel="#416b5e";pulse=8*math.sin(t*2.4)
    def panel_at(x,y,w,h):
        a.box(x,y,w,h,panel,16,mint)
    def camera(x,y):
        a.box(x-38,y-23,58,46,C,8)
        a.poly([(x+12,y-12),(x+42,y-25),(x+42,y+25),(x+12,y+12)],C)
    if kind=="video_call":
        a.text(270,240,"Chamada de vídeo",30,C)
        panel_at(181,300+pulse,178,265)
        a.box(202,320+pulse,136,205,D,10)
        camera(270,415+pulse)
        a.box(245,540+pulse,50,5,mint,2)
    elif kind=="presence_comparison":
        a.text(270,240,"Formas de presença",30,C)
        panel_at(45,329,210,180)
        panel_at(285,329,210,180)
        a.e(128,352,44,44,C)
        a.box(113,400,74,49,C,11)
        camera(390,402)
        a.text(150,481,"No local",20,C)
        a.text(390,481,"Por vídeo",20,C)
        a.line([(150,535),(270,599),(390,535)],mint,4)
        a.e(261,581+pulse,18,18,Y)
    elif kind=="privacy":
        a.text(270,240,"Proteção da privacidade",30,C)
        panel_at(162,326,216,225)
        a.box(219,413,102,86,C,11)
        a.box(238,373-pulse,64,45,D,14,mint)
        a.e(260,439,20,20,G)
        a.box(267,451,6,14,G,2)
    else:
        raise ValueError("unknown safe visual intent")
    return a.im.resize((1080,1920),Image.Resampling.LANCZOS)

def scene(plan,i,t):
    if (plan.get("id"),plan.get("version"))==("reel:editorial-camara-2662086","99248c19e9e57e"):
        from .reel_presence_art import scene as presence_scene
        return presence_scene(plan,i,t)
    if plan.get("scope")=="private_preview_only" or plan.get("art_profile") in {"minerals_value_chain","minerals_story_v2"}:
        from .reel_mineral_art import scene as mineral_scene
        return mineral_scene(plan,i,t)
    from .adaptive_contract import adaptive
    is_adaptive=adaptive(plan)
    intents=plan.get("scene_intents")
    if (is_adaptive or plan.get("manuscript_origin")=="politizei") and isinstance(intents,list) and 0<=i<len(intents):
        wanted=intents[i]
        kind=intent_kind(wanted)
        if kind:
            try:
                return intent_scene(kind,t)
            except (OSError,ValueError) as exc:
                raise VisualIntentError(i,"safe_renderer_failed","inspect_renderer_then_rerender_exact_plan") from exc
        if isinstance(wanted,str) and wanted.strip().casefold().startswith("intent:"):
            raise VisualIntentError(i,"explicit_intent_unsupported","revise_intent_and_review_new_plan")
    i=scene_index(plan,i)
    seed=plan["seed"];bg,accent,contrast=PALETTES[int(seed[:3],16)%len(PALETTES)]
    kind=PROPS[plan["topic"]];a=v.A(Image.new("RGB",(1620,2880),bg));q=min(1,t/2)
    def p(x,y,k=1):prop(a,x,y,k,kind,t)
    def h(x,y,k=1,role=0,walk=False):human(a,x,y,k,seed,role,t,walk)
    if i==0:
        interior(a,accent,t);h(220,690,2.12,0);p(405,436,1.08)
    elif i==1:
        a.box(0,565,540,395,accent)
        a.box(72,256,396,328,C,18)
        a.box(99,278,69,10,contrast,4)
        for n in range(3):a.box(100+n*23,540,14,8,accent,3)
        p(270,421,1.72)
        a.e(380,525,42,42,Y)
        a.line([(390,544),(399,554),(413,535)],G,4)
    elif i==2:
        for j in range(5):
            x=j*112;ht=155+int(seed[j],16)*9;a.box(x,565-ht,105,ht,accent,3)
            for row in range(4):
                for k in range(3):a.box(x+12+k*29,580-ht+row*30,16,19,C if (j+row+k)%3 else "#91b8b8")
            a.box(x+38,520,30,45,D,3)
        a.box(0,565,540,395,"#aeb9a3");a.box(0,611,540,9,C);h(95+70*q,710,1.5,0,True);h(435-55*q,710,1.5,1,True)
    elif i==3:
        document(a,80,240,380,420,plan["source"]["title"],seed);p(400,630,.65)
    elif i==4:
        document(a,35,220,315,420,"EVIDÊNCIA" if plan.get("scope")=="editorial_draft" else "PROPOSTA",seed);a.e(220,360,190,190,D);a.e(230,370,170,170,C);a.line([(384,520),(475,610)],D,25);p(315,448,.65)
    elif i==5:
        a.box(40,305,180,215,C,15);a.box(320,305,180,215,C,15);p(130,408,.9);a.box(363,351,94,116,"#bbd3c2",6)
        for n in range(3):
            a.box(375,369+n*32,16,16,C,3)
            a.box(401,375+n*32,41,5,G,2)
            if t>.5+n*.35:a.line([(376,376+n*32),(382,383+n*32),(394,367+n*32)],G,3)
        a.line([(230,414),(310,414)],G,6);a.poly([(310,414),(292,399),(292,429)],G);a.e(230+60*q,410,8,8,Y)
        if not is_adaptive:a.text(130,560,"ANTES",18);a.text(410,560,"HIPÓTESE",18)
    elif i==6:
        a.box(0,555,540,405,accent)
        for u in (99,441):
            a.box(u-73,345,146,185,C,15)
            a.line([(u,345),(u,244),(270,244)],G,3)
            a.e(u-7,338,14,14,Y)
        a.e(259,233,22,22,G)
        p(99,448,.88)
        a.box(396,373,90,126,"#aac4b6",6)
        a.box(408,390,65,9,G,2)
        for n in range(4):
            a.box(409,411+n*19,9,9,C,2)
            a.box(424,413+n*19,44,4,G,1)
            if t>.35*n:a.line([(409,414+n*19),(413,418+n*19),(419,408+n*19)],D,2)
        h(270,667,1.74,1)
    elif i==7:
        interior(a,accent,t);a.box(45,240,450,60,C,12);a.text(270,270,"CONTEXTO E CONSEQUÊNCIAS" if plan.get("scope")=="editorial_draft" else "PROPOSTA ≠ LEI EM VIGOR",20);h(150,690,1.65,0);h(385,690,1.65,1)
    elif i==8:
        for j in range(3):a.box(37+j*165,310,136,230,C,9);p(105+j*165,415,.65);a.text(105+j*165,575,"" if is_adaptive else ["CUSTO","ACESSO","EXECUÇÃO"][j],17)
        a.line([(105,615),(270,670),(435,615)],D,3)
    elif i==9:
        a.box(0,300,260,375,accent,8);a.box(280,250,260,425,contrast,8);p(130,345,.6);p(410,305,.6);h(130,655,1.07,0);h(410,655,1.24,2)
    elif i==10:
        a.box(40,240,460,330,C,15);a.text(270,320,"O QUE FALTA SABER?",25)
        a.e(190,380,160,160,accent);a.text(270,460,"?",65,C);h(112,715,1.25,0)
    elif i==11:
        for j in range(3):
            x=22+j*173;a.box(x,265,150,390,[accent,contrast,G][j],12);h(x+75,605,1.1,j)
        p(270,720,.55)
    else:raise ValueError("unknown scene")
    return a.im.resize((1080,1920),Image.Resampling.LANCZOS)

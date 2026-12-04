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
def human(a,x,y,k,seed,role,t,walk=False):
    rng=random.Random(seed+str(role))
    skin=rng.choice(["#92563b","#c68d66","#e1b18b","#734b36"]);hair=rng.choice(["#2f2926","#624334","#9d9b92"]);shirt=rng.choice(["#a55250","#365c80","#56826b","#c49a4f","#795f88"])
    h=rng.choice([0,1,2]);s=math.sin(t*4)*10*k if walk else 2*math.sin(t*2)*k
    for sign in (-1,1):
        a.line([(x+sign*14*k,y-75*k),(x+sign*18*k+s*.4,y-36*k),(x+sign*(18*k+s),y)],D,16*k)
    a.poly([(x-32*k,y-151*k),(x+32*k,y-151*k),(x+25*k,y-71*k),(x-25*k,y-71*k)],shirt)
    for sign in (-1,1):
        a.line([(x+sign*30*k,y-140*k),(x+sign*44*k,y-105*k),(x+sign*(34*k+s),y-88*k)],skin,13*k)
    cy=y-180*k
    if h==0:a.e(x-32*k,cy-29*k,64*k,68*k,hair)
    if h==1:
        for j in range(7):a.e(x-31*k+j*8*k,cy-29*k,17*k,20*k,hair)
    a.e(x-25*k,cy-25*k,50*k,55*k,skin)
    a.e(x-26*k,cy-29*k,52*k,(13 if h==2 else 20)*k,hair)
    for sign in (-1,1):a.e(x+sign*10*k-2*k,cy,4*k,4*k,D)
    a.line([(x-5*k,cy+15*k),(x+5*k,cy+15*k)],D,2*k)
    if h==2:
        for sign in (-1,1):a.box(x+sign*11*k-10*k,cy-4*k,20*k,12*k,None,2*k,D)
def document(a,x,y,w,h,title,seed):
    a.box(x+7,y+9,w,h,"#a4b4a2",8);a.box(x,y,w,h,C,8);a.box(x,y,w,50,G,8);a.text(x+w/2,y+25,title,19,C)
    for j in range(5):a.line([(x+20,y+78+j*33),(x+w-20-(j%3)*20,y+78+j*33)],"#b0baad",3)
SCENE_INDEX={name:i for i,name in enumerate(("human_hook","context_detail","street","document","document_detail","mechanism","mechanism_detail","people","tradeoff","comparison","questions","reflection"))}
def scene_index(plan,i):
    from .adaptive_contract import adaptive
    return SCENE_INDEX[plan["shots"][i]["kind"]] if adaptive(plan) else i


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
    if is_adaptive and isinstance(intents,list) and 0<=i<len(intents):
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
        a.box(0,525,540,225,accent);h(250,665,2.2,0);p(380,375,1.25)
    elif i==1:
        a.box(0,580,540,170,contrast);p(270,440,2.3);a.line([(540,650),(382,544),(345,495+math.sin(t)*5)],"#bd8b68",25)
    elif i==2:
        for j in range(5):
            x=j*112;ht=155+int(seed[j],16)*9;a.box(x,565-ht,105,ht,accent,3)
            for k in range(3):a.box(x+12+k*27,500-ht,15,35,C)
        a.box(0,565,540,180,"#aeb9a3");h(95+70*q,710,1.5,0,True);h(435-55*q,710,1.5,1,True)
    elif i==3:
        document(a,80,240,380,420,plan["source"]["title"],seed);p(400,630,.65)
    elif i==4:
        document(a,35,220,315,420,"EVIDÊNCIA" if plan.get("scope")=="editorial_draft" else "PROPOSTA",seed);a.e(220,360,190,190,D);a.e(230,370,170,170,C);a.line([(384,520),(475,610)],D,25);p(315,448,.65)
    elif i==5:
        a.box(40,305,180,215,C,15);a.box(320,305,180,215,C,15);p(130,408,.9);p(410,408,.9)
        a.line([(230,414),(310,414)],G,6);a.poly([(310,414),(292,399),(292,429)],G);a.e(230+60*q,410,8,8,Y)
        if not is_adaptive:a.text(130,560,"ANTES",18);a.text(410,560,"HIPÓTESE",18)
    elif i==6:
        a.box(0,565,540,175,accent);p(110,500,.95);p(405,500,.95);h(270,600,1.7,1)
        a.line([(115,375),(270,300),(405,375)],D,4)
    elif i==7:
        a.box(0,540,540,200,"#aabca8");a.box(45,240,450,60,C,12);a.text(270,270,"CONTEXTO E CONSEQUÊNCIAS" if plan.get("scope")=="editorial_draft" else "PROPOSTA ≠ LEI EM VIGOR",20);h(150,690,1.65,0);h(385,690,1.65,1)
    elif i==8:
        for j in range(3):a.box(37+j*165,310,136,230,C,9);p(105+j*165,415,.65);a.text(105+j*165,575,"" if is_adaptive else ["CUSTO","ACESSO","EXECUÇÃO"][j],17)
        a.line([(105,615),(270,670),(435,615)],D,3)
    elif i==9:
        a.box(0,300,260,375,accent,8);a.box(280,250,260,425,contrast,8);h(130,630,1.4,0);h(410,630,1.7,2);p(130,345,.6);p(410,305,.6)
    elif i==10:
        a.box(40,240,460,330,C,15);a.text(270,320,"O QUE FALTA SABER?",25)
        a.e(190,380,160,160,accent);a.text(270,460,"?",65,C);h(112,715,1.25,0)
    elif i==11:
        for j in range(3):
            x=22+j*173;a.box(x,265,150,390,[accent,contrast,G][j],12);h(x+75,605,1.1,j)
        p(270,720,.55)
    else:raise ValueError("unknown scene")
    return a.im.resize((1080,1920),Image.Resampling.LANCZOS)

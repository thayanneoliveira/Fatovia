"""Compositional low-poly assets for the experimental visual director.
A component is a customizable object, not a scene or narrative template.
"""
from math import sin,cos,pi
from market import cube,ball,draw,transform

def box(p,q,s,c,a=0,label=None):cube(*q,*s,c,p,a,label)
def ell(p,q,s,c,a=0):ball(*q,*s,c,p,a)
def cyl(mesh,p,q,s,c,a=0):draw(mesh,*q,*s,c,p,a)
def person(p,o,t):
    st=o["style"];age=st["age"];body=st["body"]
    skin,hair,shirt,pants=st["skin"],st["hair"],o["color"],st["pants"]
    girth={"slim":.16,"regular":.195,"broad":.225}[body]
    young=age=="child"; head=.183 if young else .145 if age!="teen" else .155
    shoulder=.17 if young else .21
    # Body, neck and pelvis share a single parent. All joints overlap.
    ell(p,(0,.015,0),(girth,.235,.15),shirt)
    ell(p,(0,-.185,.0),(girth*.92,.105,.145),pants)
    ell(p,(0,.232,.01),(.072,.085,.076),skin)
    look=-.16 if st["gesture"]=="check_phone" else .04*sin(t*1.2)
    face=p@transform(0,.344,.022,.018*sin(t*.7),look,.16 if st["gesture"]=="check_phone" else 0)
    ell(face,(0,.0,0),(head,.133 if young else .125,.136),skin)
    if st["haircut"]!="bald":
        ell(face,(0,.07,-.014),(head*1.03,.085,.142),hair)
    if st["haircut"]=="curly":
        for i in range(7):
            a=i*pi/6
            ell(face,(.13*cos(a),.08+.068*sin(a),-.014),(.067,.055,.09),hair)
    elif st["haircut"]=="bob":
        for side in (-1,1):ell(face,(side*.13,-.027,-.012),(.062,.113,.13),hair)
    elif st["haircut"]=="bun":
        ell(face,(0,.097,-.105),(.07,.075,.07),hair)
    for side in (-1,1):
        ell(face,(side*head*.98,-.005,0),(.025,.04,.035),skin)
        # Small recognisable facial features, not a detached/oversized emoji.
        blink=.16 if abs(t%4.1-2.7)<.09 else 1
        ell(face,(side*.056,.012,.122),(.023,.013*blink,.014),"fff2e3")
        ell(face,(side*.055,.012,.135),(.010,.010*blink,.007),"273437")
        brow=-side*.12 if st["expression"]=="concerned" else side*.06
        box(face,(side*.057,.045,.119),(.029,.006,.010),hair,brow)
    ell(face,(0,-.026,.136),(.025,.031,.017),skin)
    mouth="74514b" if st["expression"]=="concerned" else "825c50"
    ell(face,(0,-.063,.113),(.032,.006,.007),mouth)
    if st["age"]=="older_adult":
        for side in (-1,1):box(face,(side*.075,-.046,.102),(.018,.004,.008),"97736c")
    for side in (-1,1):
        gait=sin(t*3.4)*side if st["gesture"]=="walk" else 0
        hip=p@transform(side*.09,-.20,0,0,0,.23*gait)
        ell(hip,(0,-.118,0),(.077,.165,.087),pants)
        knee=hip@transform(0,-.22,0,0,0,-.15*max(0,gait))
        ell(knee,(0,-.042,.015),(.068,.094,.078),pants)
        ell(knee,(0,-.102,.075),(.088,.036,.12),"33464a")
        angle=side*.14
        forearm_x=0
        if st["gesture"]=="point" and side==1:angle=.95+.10*sin(t*2)
        elif st["gesture"]=="carry":angle=side*.14
        elif side==1 and st["gesture"] in ("offer","reach","check_phone"):
            angle=.14 if st["gesture"]=="check_phone" else .30
            forearm_x=-.95-.14*sin(t*2) if st["gesture"]=="check_phone" else -.68-.35*sin(t*1.7)
        elif st["gesture"]=="walk":angle=side*.14+.11*gait
        elif st["gesture"]=="listen" and side==-1:angle=-.26
        arm=p@transform(side*shoulder,.135,.01,angle)
        ell(arm,(0,-.075,0),(.071,.126,.085),shirt)
        elbow=arm@transform(0,-.145,.018,side*.11,0,forearm_x)
        ell(elbow,(0,-.069,.019),(.054,.102,.065),skin)
        ell(elbow,(0,-.153,.035),(.056,.055,.066),skin)
        if side==1:
            prop=st.get("prop","none")
            if prop=="bag":
                box(elbow,(0,-.24,.035),(.087,.075,.045),"c6a170")
                box(elbow,(0,-.181,.035),(.04,.033,.024),"ac946e")
            elif prop=="phone":
                box(elbow,(0,-.157,.085),(.045,.068,.014),"2d4247")
                box(elbow,(0,-.157,.101),(.036,.057,.004),"9fc9c6")
            elif prop=="folder":box(elbow,(0,-.20,.060),(.11,.125,.021),"eadcb4")
            elif prop=="fruit":ell(elbow,(0,-.171,.078),(.060,.054,.054),"c75647")

def vehicle(mesh,p,o,t):
    v=o["style"]["variant"];c=o["color"];trim=o["style"]["trim"]
    box(p,(0,-.13,0),(.47,.19,.40),c)
    if v=="car":
        box(p,(.025,.105,0),(.25,.15,.35),c)
        box(p,(0,.13,.37),(.22,.095,.012),"9fced2")
        box(p,(.25,.075,.36),(.025,.075,.012),"b2d8d7")
        box(p,(0,-.28,0),(.44,.04,.42),trim)
    elif v=="bus":
        box(p,(0,.12,0),(.46,.27,.40),c)
        box(p,(0,.36,0),(.46,.045,.39),trim)
        for i in range(4):
            x=-.33+.20*i
            box(p,(x,.215,.408),(.08,.095,.012),"b6d8dc")
        box(p,(.36,-.015,.409),(.07,.20,.012),"a2c3c7")
        box(p,(.36,-.015,.425),(.009,.20,.008),"526a72")
    else:
        box(p,(-.26,.16,0),(.18,.24,.36),c)
        box(p,(-.255,.23,.37),(.14,.09,.012),"b6d9db")
        box(p,(.185,.10,0),(.28,.29,.39),trim)
        for i in range(3):box(p,(.185,.25-.12*i,.401),(.255,.007,.012),"849b98")
    # Tires rotate around their physical axles; depth-aware proportions.
    rx=min(.13,.17*o["scale"][1]/o["scale"][0])
    for x in (-.30,.30):
        for z in (-.375,.375):
            wheel=p@transform(x,-.32,z,0,0,pi/2)
            cyl(mesh,wheel,(0,0,0),(rx,.075,.17),"263941")
            cyl(mesh,wheel,(0,.078 if z>0 else -.078,0),(rx*.6,.012,.10),"9daead")
            for side in (-1,1):
                box(p,(x+side*rx*.25,-.32,z+(.088 if z>0 else -.088)),(.013,.016,.004),"acbdbb",t)
    for x,col in [(-.476,"f4e7ba"),(.476,"bd514c")]:
        for z in (-.27,.27):box(p,(x,-.105,z),(.013,.046,.068),col)
    box(p,(0,-.07,.411),(.42,.012,.008),trim)
def building(p,o):
    s=o["style"];v=s["variant"];trim,roof=s["trim"],s["roof"]
    box(p,(0,-.075,0),(.46,.39,.43),o["color"])
    if v=="home":
        box(p,(-.23,.365,0),(.28,.055,.46),roof,.34)
        box(p,(.23,.365,0),(.28,.055,.46),roof,-.34)
    else:box(p,(0,.34,0),(.48,.05,.45),roof)
    box(p,(0,-.29,.438),(.10,.174,.015),trim)
    box(p,(.05,-.29,.457),(.009,.010,.008),"6a817f")
    for i,x in enumerate((-.30,.0,.30)):
        if i!=1 or v not in ("hospital","shop"):
            box(p,(x,.09,.441),(.104,.10,.013),trim)
            box(p,(x,.09,.458),(.084,.078,.008),"a5cdd0")
            box(p,(x,.09,.469),(.009,.078,.005),trim)
    if v in ("hospital","office"):
        for x in (-.30,.30):
            box(p,(x,-.20,.44),(.10,.081,.012),trim)
            box(p,(x,-.20,.455),(.08,.065,.007),"b8d8d4")
    if v=="hospital":
        box(p,(0,.12,.453),(.076,.032,.018),"be574a")
        box(p,(0,.12,.455),(.031,.077,.018),"be574a")
    if o.get("label"):
        box(p,(0,.27,.456),(.31,.06,.019),trim,label="DSL:"+o["label"])
    # Small plinth and entrance canopy.
    box(p,(0,-.48,0),(.49,.022,.47),roof)
    if v in ("shop","hospital"):
        box(p,(0,-.06,.47),(.21,.025,.035),roof)
def stall(p,o,t):
    st=o["style"];trim=st["trim"];body=o["color"]
    for x in (-.43,.43):
        for z in (-.36,.36):box(p,(x,-.03,z),(.023,.45,.025),trim)
    box(p,(0,-.24,0),(.43,.05,.39),trim)
    box(p,(0,-.33,0),(.42,.07,.37),body)
    box(p,(0,.43,0),(.48,.04,.43),body)
    for x in (-.30,-.10,.10,.30):box(p,(x,.43,.434),(.045,.035,.013),"eee4c9")
    if o.get("label"):box(p,(0,.33,.443),(.32,.051,.012),trim,label="DSL:"+o["label"])
    colors={"fruit":["c75647","e0b959","78a66c"],"vegetables":["84a95b","d9864e","689c71"],"mixed":["c75647","e0b959","83b16e"]}[st["produce"]]
    for i,x in enumerate((-.27,0,.27)):
        box(p,(x,-.167,.03),(.118,.025,.22),"a88c62")
        for j,z in enumerate((-.10,.01,.12)):
            ell(p,(x+.024*sin(t+j)*(.6 if i==1 else .1),-.105,z),(.060,.040,.055),colors[(i+j)%3])
def tree(p,o):
    s=o["style"];v=s["variant"]
    ell(p,(0,-.13,0),(.067,.34,.066),s["trunk"])
    if v=="tall":ell(p,(0,.18,0),(.23,.30,.22),o["color"])
    else:
        w=.24 if v=="round" else .31
        ell(p,(0,.24,0),(w,.23,.28),o["color"])
        for side in (-1,1):ell(p,(side*.19,.18,0),(.19,.18,.20),o["color"])
def component(mesh,p,o,t):
    s=o["shape"]
    if s=="person":person(p,o,t)
    elif s=="vehicle":vehicle(mesh,p,o,t)
    elif s=="building":building(p,o)
    elif s=="stall":stall(p,o,t)
    elif s=="tree":tree(p,o)
    else:raise ValueError("unknown visual component")

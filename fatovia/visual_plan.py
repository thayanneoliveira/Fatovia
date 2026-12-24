"""Scene description contract for an editorial 3D director. Data only, no execution.
This prototype is not connected to production. Technical restrictions protect
rendering; editorial quality and factual fidelity remain independent review.
"""
import hashlib,json,math,re
SCHEMA="fatovia-visual-v1"
IDENT=re.compile(r"[a-z][a-z0-9_]{0,39}\Z")
HEX=re.compile(r"[0-9a-fA-F]{6}\Z")
MAX_SHOTS=30
MAX_OBJECTS=80
MAX_TOTAL_OBJECTS=1500

def req(ok,reason):
    if not ok:raise ValueError(reason)
def keys(v,required,optional=()):
    req(isinstance(v,dict) and set(required)<=set(v)<=set(required)|set(optional),"unexpected or missing properties")
def num(x,lo,hi):
    req(type(x) in (int,float) and math.isfinite(x) and lo<=x<=hi,"out-of-range number")
    return float(x)
def vec(v,lo,hi,length=3):
    req(isinstance(v,list) and len(v)==length,"invalid vector")
    return [num(n,lo,hi) for n in v]
def txt(v,max_len):
    req(isinstance(v,str) and 0<len(v.strip())<=max_len and not any(ord(c)<32 for c in v),"invalid text")
    return v.strip()
def identifier(v):
    req(isinstance(v,str) and IDENT.fullmatch(v),"invalid identifier")
    return v
def color(v):
    req(isinstance(v,str) and HEX.fullmatch(v),"invalid RGB")
    return v.lower()
def plain_label(v):
    # Labels are printed as text only; no HTML, URI, markup or file paths.
    v=txt(v,36)
    req(not any(c in v for c in '<>{}\\/'),'invalid label')
    return v

def camera(v):
    keys(v,("start","end","focal"))
    a,b=vec(v["start"],-18,18),vec(v["end"],-18,18)
    req(2.5<=a[2]<=18 and 2.5<=b[2]<=18,"camera must face scene")
    return dict(start=a,end=b,focal=num(v["focal"],1.2,3.6))
ASSET_WEIGHTS={"box":1,"sphere":1,"cylinder":1,"person":34,"vehicle":22,"building":26,"stall":24,"tree":8}
def choice(v,items):
    req(isinstance(v,str) and v in items,"invalid component variant")
    return v
def component_style(shape,v):
    if shape=="person":
        keys(v,("skin","hair","age","body","haircut","gesture","expression"),("pants","prop",))
        return dict(skin=color(v["skin"]),hair=color(v["hair"]),
            age=choice(v["age"],("adult","older_adult","teen","child")),
            body=choice(v["body"],("slim","regular","broad")),
            haircut=choice(v["haircut"],("short","curly","bob","bun","bald")),
            gesture=choice(v["gesture"],("wait","walk","point","carry","listen","offer","check_phone","reach")),
            expression=choice(v["expression"],("neutral","concerned","curious","calm")),
            pants=color(v.get("pants","3c4950")),
            prop=choice(v.get("prop","bag" if v["gesture"]=="carry" else "phone" if v["gesture"]=="check_phone" else "none"),("none","bag","phone","folder","fruit")))
    if shape=="vehicle":
        keys(v,("variant",),("trim",))
        return dict(variant=choice(v["variant"],("car","bus","truck")),
                    trim=color(v.get("trim","d9e0d9")))
    if shape=="building":
        keys(v,("variant",),("trim","roof"))
        return dict(variant=choice(v["variant"],("home","shop","hospital","office","warehouse")),
                    trim=color(v.get("trim","d8e4d8")),roof=color(v.get("roof","526761")))
    if shape=="stall":
        keys(v,("produce",),("trim",))
        return dict(produce=choice(v["produce"],("fruit","vegetables","mixed")),
                    trim=color(v.get("trim","c6a67a")))
    if shape=="tree":
        keys(v,("variant",),("trunk",))
        return dict(variant=choice(v["variant"],("round","tall","broad")),trunk=color(v.get("trunk","80634b")))
    req(v=={},"primitive cannot include a component style")
    return {}

def object3d(v):
    keys(v,("id","shape","position","scale","color"),("rotation","label","motion","style"))
    req(isinstance(v["shape"],str) and v["shape"] in ASSET_WEIGHTS,"unsupported primitive or component")
    out=dict(id=identifier(v["id"]),shape=v["shape"],position=vec(v["position"],-20,20),
             scale=vec(v["scale"],.015,12),color=color(v["color"]),
             rotation=vec(v.get("rotation",[0,0,0]),-6.29,6.29))
    if v["shape"] not in ("box","sphere","cylinder"):
        out["style"]=component_style(v["shape"],v.get("style",{}))
    elif "style" in v:
        component_style(v["shape"],v["style"])
    if "label" in v:
        req(v["shape"] in ("box","building","stall"),"labels require flat surface")
        out["label"]=plain_label(v["label"])
    if "motion" in v:
        m=v["motion"];keys(m,("offset","rotation","duration"),("delay",))
        offset=vec(m["offset"],-12,12)
        req(all(-20<=a+b<=20 for a,b in zip(out["position"],offset)),"motion leaves scene bounds")
        out["motion"]=dict(offset=offset,rotation=vec(m["rotation"],-6.29,6.29),
                           duration=num(m["duration"],.10,12),delay=num(m.get("delay",0),0,12))
    return out
def compile_plan(draft,script):
    """Bind a validated visual plan to exact narration; never edits the script."""
    keys(draft,("schema","shots"))
    req(draft["schema"]==SCHEMA,"unsupported schema")
    req(isinstance(script,str) and 1<=len(script.split())<=400,"invalid script")
    shots=draft["shots"]
    req(isinstance(shots,list) and 2<=len(shots)<=MAX_SHOTS,"invalid shot count")
    result=[];seen=set();starts=[];total=0;weighted=0
    for x in shots:
        keys(x,("id","start_word","intent","background","camera","objects"),("focus",))
        id=identifier(x["id"]);req(id not in seen,"duplicate shot");seen.add(id)
        i=x["start_word"];req(type(i) is int and 0<=i<len(script.split()),"invalid word index");starts.append(i)
        objects=x["objects"];req(isinstance(objects,list) and 1<=len(objects)<=MAX_OBJECTS,"invalid object count")
        total+=len(objects);req(total<=MAX_TOTAL_OBJECTS,"object budget exhausted")
        objects=[object3d(o) for o in objects]
        cost=sum(ASSET_WEIGHTS[o["shape"]] for o in objects)
        weighted+=cost;req(cost<=350 and weighted<=5000,"component render budget exhausted")
        req(len({o["id"] for o in objects})==len(objects),"duplicate object")
        focus=x.get("focus",[])
        req(isinstance(focus,list) and len(focus)<=len(objects) and all(isinstance(k,str) for k in focus),"invalid focus")
        req(len(set(focus))==len(focus) and set(focus)<={o["id"] for o in objects},"unknown or duplicate focus object")
        result.append(dict(id=id,start_word=i,intent=txt(x["intent"],300),background=color(x["background"]),
                           camera=camera(x["camera"]),objects=objects,focus=focus))
    req(starts[0]==0 and starts==sorted(set(starts)),"shot word order")
    return dict(renderer="declarative-3d-v1",script_sha256=hashlib.sha256(script.encode()).hexdigest(),
                scenes=[[x["start_word"],x["id"],""] for x in result],
                shot_specs={x["id"]:x for x in result})
def plan_digest(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

"""Clean approved reference layout. No clipping, no ornamental filler."""
from pathlib import Path
from PIL import Image,ImageDraw
from .premium_carousel import font,lines,CREAM,GOLD,SAGE
from .brand import approved_logo,fit_logo
from .carousel_guided import REVISION,validate,caption
def text(d,s,x,y,w,h,hi,lo,bold=False,serif=False,color=CREAM):
    if not s:return y
    for size in range(hi,lo-1,-2):
        f=font(size,serif,bold)
        try:rows=lines(d,s,f,w)
        except ValueError:continue
        # Serif glyphs may have negative left bearings (e.g. J and italic shapes).
        # Position the actual ink box, not the nominal baseline, inside the safe area.
        bounds=[d.textbbox((0,0),row,font=f) for row in rows]
        step=max(int(size*1.32),max((e-b for a,b,c,e in bounds),default=0)+8)
        height=(len(rows)-1)*step+max((e-b for a,b,c,e in bounds),default=0)
        if height<=h and all(c-a<=w for a,b,c,e in bounds):
            for i,(row,(a,b,c,e)) in enumerate(zip(rows,bounds)):
                d.text((x-a,y+i*step-b),row,font=f,fill=color)
            return y+height
    raise ValueError("clean_card_text_does_not_fit")
def diagram(d,v,y):
    if v["kind"]=="none":return y
    if y+225>1025:raise ValueError("diagram_overlap")
    for i,label in enumerate(v["labels"]):
        x=72+i*490
        d.rounded_rectangle((x,y,x+435,y+190),radius=20,outline="#557C65",fill="#19443A",width=3)
        text(d,label,x+22,y+38,391,118,39,31,True,color=SAGE)
    if v["kind"]=="flow":
        d.line((510,y+95,558,y+95),fill=GOLD,width=6)
        d.line((545,y+80,558,y+95,545,y+110),fill=GOLD,width=6)
    return y+225
def card(path,number,c,item,draft):
    im=Image.new("RGB",(1080,1350),"#103629");d=ImageDraw.Draw(im)
    for y in range(1350):
        t=y/1349;d.line((0,y,1079,y),fill=(int(16-5*t),int(54-11*t),int(41-8*t)))
    logo=approved_logo()
    if logo is not None:
        mark=fit_logo(logo,340,70);im.paste(mark,(72,48),mark)
    else:text(d,"FATO.VIA",72,48,360,76,36,32,True)
    text(d,c["label"].upper(),550,58,458,56,25,23,color=SAGE)
    d.line((72,130,1008,130),fill=GOLD,width=3)
    y=text(d,c["headline"],72,188,936,338,82,58,True,True)+44
    d.line((72,y,188,y),fill=GOLD,width=6);y+=42
    if number<7:
        y=diagram(d,c["visual"],y)
        y=text(d,c["body"],72,y,936,1140-y,46,36)
    else:
        y=text(d,c["body"],72,y,936,180,42,34)+22 if c["body"] else y
        y=text(d,draft["save_cta"],100,y,908,160,40,32,True)+28
        y=text(d,draft["share_cta"],100,y,908,180,39,31)+30
        if y>1130:raise ValueError("closing_overflow")
        text(d,"Fontes: "+(item.get("source_name") or "Câmara dos Deputados")+" | legenda",72,1150,936,65,26,24,color=SAGE)
    if y>1140:raise ValueError("clean_card_footer_overlap")
    d.line((72,1222,1008,1222),fill="#557C65",width=2)
    text(d,"@fato.via",72,1250,700,65,31,29,color=SAGE)
    text(d,"%02d / 07"%number,840,1250,168,65,31,27,True,color=GOLD)
    Path(path).parent.mkdir(parents=True,exist_ok=True);im.save(path,"JPEG",quality=91,optimize=True,subsampling=0)
    return str(path)
def render(item,root="docs/media"):
    draft=validate(item,item["guided_carousel"]);paths=[]
    dest=Path(root)/item["id"].replace(":","-")/item["version"]/REVISION
    try:
        for i,c in enumerate(draft["cards"],1):paths.append(card(dest/("%02d.jpg"%i),i,c,item,draft))
    except Exception:
        for p in paths:Path(p).unlink(missing_ok=True)
        raise
    item.update(template_revision=REVISION,cards=paths,caption=caption(item,draft))
    if approved_logo() is not None:
        from .engine import load
        item["brand_sha256"]=load("data/multiformat_experiment.json")["approved_logo"]["sha256"]
    return item

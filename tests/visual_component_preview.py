"""Synthetic component render acceptance. No user data, no publication."""
from pathlib import Path
from PIL import Image,ImageDraw
import os,sys
from fatovia.visual_plan import compile_plan
from declarative import provider

def o(id,shape,pos,scale,color,style=None,motion=None,rotation=None,label=None):
    x=dict(id=id,shape=shape,position=pos,scale=scale,color=color)
    if style is not None:x["style"]=style
    if motion is not None:x["motion"]=motion
    if rotation is not None:x["rotation"]=rotation
    if label is not None:x["label"]=label
    return x
def person(id,pos,scale,shirt,skin,hair,age,body,haircut,gesture,expression,pants,**kwargs):
    return o(id,"person",pos,scale,shirt,dict(skin=skin,hair=hair,age=age,body=body,haircut=haircut,gesture=gesture,expression=expression,pants=pants,**({"prop":"fruit"} if gesture=="offer" else {})),**kwargs)
def m(x,y,z,duration=2):
    return dict(offset=[x,y,z],rotation=[0,0,0],duration=duration)
def scene(id,i,objects,focus,cam=(2,1.8,6.9),end=(1,1.4,6.2),bg="b5d8d6"):
    return dict(id=id,start_word=i,intent="Visualize a concrete event",background=bg,camera=dict(start=list(cam),end=list(end),focal=2.20),objects=objects,focus=focus)
ground=o("ground","box",[0,-1.02,0],[12,.12,12],"b6bbb4")
street=o("road","box",[0,-.97,0],[12,.035,2.2],"566568")
sidewalk=o("sidewalk","box",[0,-.94,1.8],[12,.09,1.6],"d1c9b2")
waiting=person("waiting",[.65,.05,1.9],[1.25,1.87,1.15],"427d82","b77752","b4b4ac","older_adult","regular","short","check_phone","concerned","455861")
walker=person("walker",[-.9,.08,1.7],[1.25,1.87,1.15],"d39b55","704631","392827","adult","broad","curly","walk","calm","3f5360",motion=m(.5,0,0))
bus=o("bus","vehicle",[-2.0,-.10,-.15],[3.8,1.54,1.25],"3c8179",dict(variant="bus",trim="e3c261"),motion=m(1.6,0,0))
office=o("office","building",[-2,.64,-2.4],[2.7,3.2,1.7],"d6d2b7",dict(variant="office",trim="657c80",roof="465c5c"))
trees=o("tree","tree",[2.2,.3,-1.4],[1.5,2.52,1.3],"628b67",dict(variant="broad"))
transit=[
scene("bus_arrives",0,[ground,street,sidewalk,office,trees,waiting,walker,bus],["bus","waiting","walker"],cam=(2.3,1.7,7.3),end=(1.7,1.3,6.7)),
scene("waiting",6,[ground,street,sidewalk,office,trees,waiting,walker,bus],["waiting"],cam=(1.1,.55,4.8),end=(.7,.4,4.5)),
]
floor=o("ground","box",[0,-1.02,0],[12,.15,12],"ab9d88")
stall=o("stall","stall",[-.95,.20,-.15],[2.55,2.24,1.25],"a64731",dict(produce="mixed",trim="876d4e"))
seller=person("seller",[-.75,.02,-.6],[1.3,1.83,1.18],"b8cb7f","c38e66","432e25","adult","broad","short","offer","curious","514c47")
buyer=person("buyer",[.92,.04,1.16],[1.18,1.83,1.12],"9076aa","e0b08e","493128","adult","slim","bun","carry","concerned","263c4a",motion=m(-.25,0,0))
shop=o("shop","building",[1.45,.72,-2.3],[2.9,3.3,1.3],"e5cbb0",dict(variant="shop",trim="9e583d",roof="87594a"))
truck=o("truck","vehicle",[2.0,-.13,-1.35],[3.0,1.7,1.23],"a7b4b4",dict(variant="truck",trim="c5a984"),motion=m(-.75,0,0))
market=[
scene("produce_exchange",0,[floor,stall,seller,buyer,shop,truck],["seller","buyer","stall"],cam=(1.9,1.25,6.5),end=(1,1,5.9),bg="e8d4b9"),
scene("delivery",6,[floor,stall,seller,buyer,shop,truck],["seller","buyer"],cam=(2.1,1.1,5.5),end=(1.7,.9,5.1),bg="e8d4b9")
]
def exercise(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    montage=Image.new("RGB",(4*270,2*480),"white")
    i=0
    for name,script,shots in [("transport","Uma passageira espera enquanto o ônibus chega e outro passageiro caminha.",transit),("mercado","Na feira uma compradora recebe frutas do vendedor enquanto o caminhão entrega mercadorias.",market)]:
        plan=compile_plan(dict(schema="fatovia-visual-v1",shots=shots),script)
        frame=provider(plan)
        for s in shots:
            a=frame(0,s["id"],0);b=frame(2,s["id"],2)
            assert a.size==b.size==(1080,1920)
            assert a.tobytes()!=b.tobytes()
            for j,img in enumerate((a,b)):
                img.save(out/(s["id"]+str(j)+".jpg"),quality=91)
                montage.paste(img.resize((270,480),Image.Resampling.LANCZOS),(i*270,j*480))
            i+=1
    montage.save(out/"montage.jpg",quality=94)
if __name__=="__main__":exercise(sys.argv[1])

"""Isolated finite 3D scene interpreter: pure data, no arbitrary Python/URLs.
Uses shared software OpenGL 4x MSAA and renders native 1080x1920 RGB.
"""
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import trimesh
import market
from market import ctx,fb,program,transform,W,H

_cylinder=market.mesh(trimesh.creation.cylinder(radius=1,height=2,sections=40))
_shapes={"box":market.box,"sphere":market.orb,"cylinder":_cylinder}
def smooth(v):
    v=max(0.,min(1.,v))
    return v*v*(3-2*v)
def mix(a,b,t):
    return [x+(y-x)*t for x,y in zip(a,b)]
@lru_cache(maxsize=128)
def _label(text):
    im=Image.new("RGB",(768,480),"#e8ece2")
    d=ImageDraw.Draw(im)
    fontpath="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    for z in range(78,23,-2):
        f=ImageFont.truetype(fontpath,z)
        if f.getlength(text)<=690:break
    else:raise ValueError("label exceeds texture")
    d.rounded_rectangle((15,15,753,465),radius=30,fill="#e8ece2",outline="#47766b",width=8)
    d.text((384,240),text,font=f,anchor="mm",fill="#21463c")
    tex=ctx.texture(im.size,3,im.tobytes());tex.build_mipmaps()
    return tex
_old_paper=market.paper
market.paper=lambda label:_label(label[4:]) if label.startswith("DSL:") else _old_paper(label)
def provider(plan):
    if plan.get("renderer")!="declarative-3d-v1":raise ValueError("unsupported plan")
    shots=plan["shot_specs"]
    def frame(t,kind,dt):
        spec=shots[kind]
        bg=[int(spec["background"][i:i+2],16)/255.0 for i in (0,2,4)]
        fb.use();ctx.clear(*bg,1,depth=1)
        cam=spec["camera"]
        x,y,z=mix(cam["start"],cam["end"],smooth(dt/3))
        f=cam["focal"]
        vp=np.array([[f*16/9,0,0,0],[0,f,0,0],[0,0,-1.002,-.2002],[0,0,-1,0]],dtype="f4")
        program["vp"].write((vp@transform(-x,-y,-z)).T.tobytes())
        for o in spec["objects"]:
            pos=o["position"];rot=o["rotation"]
            if "motion" in o:
                m=o["motion"];q=smooth((dt-m["delay"])/m["duration"])
                pos=[a+b*q for a,b in zip(pos,m["offset"])]
                rot=[a+b*q for a,b in zip(rot,m["rotation"])]
            p=transform(*pos,rot[2],rot[1],rot[0])
            label="DSL:"+o["label"] if "label" in o else None
            market.draw(_shapes[o["shape"]],0,0,0,*o["scale"],o["color"],p,0,label)
        return Image.frombytes("RGB",(W,H),fb.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return frame

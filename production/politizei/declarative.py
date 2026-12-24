"""Isolated finite 3D scene interpreter: pure data, no arbitrary Python/URLs.
Uses shared software OpenGL 4x MSAA and renders native 1080x1920 RGB.
"""
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import trimesh
import market
from market import ctx,fb,program,transform,W,H
from visual_components import component

# Contract coordinates use full width/height/depth and Y-up cylinders.
_cyl=trimesh.creation.cylinder(radius=1,height=2,sections=40)
_cyl.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
_cylinder=market.mesh(_cyl)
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
def shot_points(spec):
    # Large slabs/walls define the environment, not the subject framing.
    # Do not discard other objects: moving and labelled subjects use their
    # complete swept bounding envelope.
    focus=set(spec.get("focus",[]))
    objects=[o for o in spec["objects"] if o["id"] in focus] if focus else [o for o in spec["objects"] if max(o["scale"])<8 or "label" in o or "motion" in o]
    if not objects:objects=spec["objects"]
    points=[]
    for o in objects:
        for q in (0.,1.):
            pos=o["position"];rot=o["rotation"]
            if "motion" in o:
                m=o["motion"]
                pos=[a+b*q for a,b in zip(pos,m["offset"])]
                rot=[a+b*q for a,b in zip(rot,m["rotation"])]
            p=transform(*pos,rot[2],rot[1],rot[0])
            hx,hy,hz=[k*(.60 if o["shape"] not in _shapes else .5) for k in o["scale"]]
            for sx in (-1,1):
                for sy in (-1,1):
                    for sz in (-1,1):
                        points.append((p@np.array([sx*hx,sy*hy,sz*hz,1]))[:3])
    return np.array(points)
def view_matrix(eye,target,points,f,closeup=False):
    eye=np.asarray(eye,dtype=float);target=np.asarray(target,dtype=float)
    forward=target-eye
    length=np.linalg.norm(forward)
    if length<.1:raise ValueError("camera target coincides with eye")
    forward/=length
    world_up=[0,0,1] if abs(np.dot(forward,[0,1,0]))>.98 else [0,1,0]
    right=np.cross(forward,world_up);right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    # Ensure foreground action, labels and contrast all remain inside frame.
    # Hold the framing constant for the shot's full motion envelope.
    rel=points-eye
    depth=rel@forward;xx=rel@right;yy=rel@up
    required=np.max(np.maximum(abs(xx)*f*16/9/.90,abs(yy)*f/.74)-depth)
    move=max(-.55*length if closeup else 0.,float(required),.35-float(np.min(depth)))
    if move>25:raise ValueError("scene cannot be framed within depth budget")
    eye-=forward*move
    return np.array([[*right,-np.dot(right,eye)],[*up,-np.dot(up,eye)],[-forward[0],-forward[1],-forward[2],np.dot(forward,eye)],[0,0,0,1]],dtype="f4")
def provider(plan):
    if plan.get("renderer")!="declarative-3d-v1":raise ValueError("unsupported plan")
    shots=plan["shot_specs"]
    framing={}
    for kind,s in shots.items():
        points=shot_points(s)
        framing[kind]=(points,(points.min(axis=0)+points.max(axis=0))/2)
    def frame(t,kind,dt):
        spec=shots[kind]
        bg=[int(spec["background"][i:i+2],16)/255.0 for i in (0,2,4)]
        fb.use();ctx.clear(*bg,1,depth=1)
        cam=spec["camera"]
        x,y,z=mix(cam["start"],cam["end"],smooth(dt/3))
        f=cam["focal"]
        vp=np.array([[f*16/9,0,0,0],[0,f,0,0],[0,0,-1.002,-.2002],[0,0,-1,0]],dtype="f4")
        points,target=framing[kind]
        program["vp"].write((vp@view_matrix([x,y,z],target,points,f,bool(spec.get("focus")))).T.tobytes())
        for o in spec["objects"]:
            pos=o["position"];rot=o["rotation"]
            if "motion" in o:
                m=o["motion"];q=smooth((dt-m["delay"])/m["duration"])
                pos=[a+b*q for a,b in zip(pos,m["offset"])]
                rot=[a+b*q for a,b in zip(rot,m["rotation"])]
            p=transform(*pos,rot[2],rot[1],rot[0])
            label="DSL:"+o["label"] if "label" in o else None
            if o["shape"] in _shapes:
                market.draw(_shapes[o["shape"]],0,0,0,*[s*.5 for s in o["scale"]],o["color"],p,0,label)
            else:
                p[:3,:3]*=o["scale"]
                component(_cylinder,p,o,dt)
        return Image.frombytes("RGB",(W,H),fb.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return frame

"""First-frame hook, measured subtitle bounds and audio-led cuts."""
from datetime import date
from importlib import import_module
from functools import lru_cache
from PIL import ImageFont
from PIL import Image,ImageDraw
from bisect import bisect_right
from pathlib import Path
import json,math,subprocess,sys

@lru_cache(None)
def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)

def scene_provider(day,plan):
    stamp=date.fromisoformat(day).isoformat().replace('-','_')
    if plan.get('renderer')=='hybrid-2d':
        return import_module('production.politizei.hybrid2d').make_scene(plan)
    if plan.get('renderer')=='market-3d':
        name='market'
    elif plan.get('renderer')=='edition-3d':
        name='scene_'+stamp
    else:
        raise ValueError('Select a 3D scene module for this edition')
    return import_module(name).scene

def spoken_at(words,t):
    return ' '.join(w['text'] for w in words if w['start']<=t)

def wrap(text,z,width):
    lines=[]
    for w in text.split():
        if not lines or font(z).getlength(lines[-1]+' '+w)>width:lines.append(w)
        else:lines[-1]+=' '+w
    if len(lines)>1 and len(lines[-1])<8 and len(lines[-2].split())>2:
        a,b=lines[-2].rsplit(' ',1)
        if font(z).getlength(b+' '+lines[-1])<=width:lines[-2],lines[-1]=a,b+' '+lines[-1]
    return lines

def stable_caption_layout(words,t,z=53,width=836):
    """Layout a whole phrase once, while emitting only its already spoken prefix.
    Fixed baselines prevent text reflow or overlap at word transitions.
    """
    full=wrap(' '.join(w['text'] for w in words),z,width)
    if len(full)>3:raise ValueError('caption phrase exceeds safe area')
    count=sum(len(w['text'].split()) for w in words if w['start']<=t)
    visible=[]
    for l in full:
        tokens=l.split()
        visible.append(' '.join(tokens[:count]))
        count=max(0,count-len(tokens))
    return full,visible

def draw_stable_caption(im,words,t):
    full,visible=stable_caption_layout(words,t)
    if not any(visible):return
    z=53;lh=z+12;x=505;y=1375-(len(full)-1)*65
    # Keep fixed text origins, let the single opaque box grow with spoken words.
    lefts=[x-font(z).getlength(l)/2 for l in full]
    active=[j for j,l in enumerate(visible) if l]
    left=min(lefts[j] for j in active)-27
    right=max(lefts[j]+font(z).getlength(visible[j]) for j in active)+27
    bottom=y+42+(max(active)+1)*lh
    assert left>=48 and right<=970 and bottom<=1510
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((left,y,right,bottom),radius=31,fill='#052320')
    for j,l in enumerate(visible):
        if l:
            # Anchor each partial line to the full line's left edge.
            line_left=x-font(z).getlength(full[j])/2
            d.text((line_left,y+20+j*lh+lh//2),l,font=font(z),anchor='lm',fill='#fffbeb')

def fit_hook(text):
    # Preserve the exact approved hook while making long hooks fit the safe area.
    # Keep familiar short hooks at the previous size; longer ones get up to four lines.
    for z in range(66,47,-2):
        lines=wrap(text,z,838)
        if (1<=len(lines)<=4 and ' '.join(lines)==' '.join(text.split())
            and max(font(z).getlength(line) for line in lines)<=838
            and 263+50+len(lines)*(z+12)<=660):
            return lines,z
    raise ValueError('hook exceeds the safe readable cover area; return to editorial')

def edition_groups(aligned, starts):
    # Break only at script boundaries, including collapsed number spans.
    positions={w['reference_start']:i for i,w in enumerate(aligned)}
    if not starts or starts[0]!=0 or starts!=sorted(set(starts)) or not set(starts)<=positions.keys():
        raise ValueError('Invalid caption boundaries')
    cuts=[positions[i] for i in starts]+[len(aligned)]
    return [([w['text'] for w in aligned[a:b]],aligned[a:b]) for a,b in zip(cuts,cuts[1:])]

def validate_render_input(row,plan):
    if not isinstance(row.get('opening'),str) or not row['opening'].strip() or not isinstance(row.get('script'),str) or not row['script'].strip():
        raise ValueError('missing opening or script')
    if plan.get('renderer')=='hybrid-2d':
        # Editorial meaning (including the closing effect) is judged by the
        # independent and Muse reviewers, not the private media renderer.
        # Structured Muse direction is already bound to the exact script.
        # Do not require a duplicate, unused free-prose heading.
        import_module('production.politizei.hybrid2d').validate(plan,row['script'])
    else:
        if not row['script'].endswith('?'):
            raise ValueError('missing closing question')
        if not row.get('direction'):
            raise ValueError('missing legacy visual direction')

def render(row,plan,aligned,groups,fp,duration,out):
    validate_render_input(row,plan)
    scene=scene_provider(row['day'],plan)
    shots=plan['scenes']
    starts=[next(a['start'] for a in aligned if a['reference_start']<=idx<=a['reference_end']) for idx,*_ in shots]
    starts[0]=0
    # Keep the opening shot until the hook has faded out.
    if len(starts)>1:starts[1]=max(3.25,starts[1])
    assert starts==sorted(set(starts)) and shots[0][0]==0
    assert all(0<=t<duration for t in starts)
    if 'caption_starts' in plan:
        groups=edition_groups(aligned,plan['caption_starts'])
    ts=[ws[0]['start'] for _,ws in groups]
    hook,hook_size=fit_hook(row['opening'])
    def panel(im,lines,z,y,fade=1,center=True,accent=False):
        layer=Image.new('RGBA',im.size)
        d=ImageDraw.Draw(layer)
        width=max(font(z).getlength(l) for l in lines)
        assert width<=850 and y+50+len(lines)*(z+12)<=1510
        x=505 if center else 82
        left=x-width/2-27 if center else x-24
        assert left>=48 and left+width+54<=970
        d.rounded_rectangle((left,y,left+width+54,y+42+len(lines)*(z+12)),radius=31,fill=(5,35,32,int(234*fade)))
        for j,line in enumerate(lines):
            color=(213,245,152) if accent and j==len(lines)-1 else (255,251,235)
            d.text((x,y+20+j*(z+12)+(z+12)//2),line,font=font(z),anchor='mm' if center else 'lm',fill=(*color,int(255*fade)))
        im.paste(layer,mask=layer.getchannel('A'))
    def frame(t):
        j=bisect_right(starts,t)-1
        _,kind,banner=shots[j]
        im=scene(t,kind,t-starts[j])
        if im.size!=(1080,1920) or im.mode!='RGB':raise ValueError('Invalid scene frame')
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((64,170,308,234),radius=30,fill='#082f2a')
        d.text((186,201),'@fato.via',font=font(38),anchor='mm',fill='#d2f593')
        if t<3.25:panel(im,hook,hook_size,263,min(1,(3.25-t)*4),False,True)
        else:
            if banner:panel(im,[banner],40,290)
            g=bisect_right(ts,t)-1
            if g<0:return im
            # Hybrid mode keeps one stable opaque caption layer with fixed baselines.
            if plan.get('renderer')=='hybrid-2d':
                draw_stable_caption(im,groups[g][1],t)
                return im
            # Reveal only spoken words, including the closing question.
            current=spoken_at(groups[g][1],t)
            lines=wrap(current,53,836)
            if 'caption_starts' in plan and g and len(current.split())==1 and ts[g-1]>=3.25:
                # Keep preceding context visible until the second word arrives.
                previous=wrap(spoken_at(groups[g-1][1],t),53,836)
                lines=previous[-2:]+[current]
            assert len(lines)<=3
            y=258 if (kind in ('buyer','goods') or 'caption_starts' in plan) and not banner else 1375-(len(lines)-1)*65
            panel(im,lines,53,y)
        return im
    dur=min(duration+.72,120)
    assert duration<=dur
    cover=frame(0)
    cover.save(out/'cover.jpg',quality=96)
    sheet=Image.new('RGB',(900,320*math.ceil(len(shots)/5)))
    for j,t in enumerate(starts):
        sheet.paste(frame(t+.45).resize((180,320)),(j%5*180,j//5*320))
    sheet.save(out/'storyboard.jpg',quality=94)
    (out/'direction.json').write_text(json.dumps(dict(hook=row['opening'],cuts=starts,word_count=len(aligned),duration=dur),ensure_ascii=False))
    if '--test' in sys.argv:
        for w in aligned:frame(w['start'])
        return
    target=out/'reel.mp4'
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-i',str(fp),'-c:v','libx264','-profile:v','high','-level:v','4.0','-r','24','-fps_mode','cfr','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-af','loudnorm=I=-16:TP=-1.5:LRA=11,apad','-t',str(dur),'-ar','48000','-c:a','aac','-b:a','160k','-movflags','+faststart',str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for n in range(math.ceil(dur*24)):proc.stdin.write(frame(n/24).tobytes())
    if proc.returncode:raise ValueError('encoder failed')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True)
    return target

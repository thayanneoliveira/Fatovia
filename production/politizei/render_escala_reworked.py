import json, subprocess, math, sys, os
from PIL import Image,ImageDraw
from pathlib import Path
from bisect import bisect_right
from vertical import font,wrap,edition_groups,spoken_at
from scene_2026_12_22_refined import scene
p=Path(os.environ['FATOVIA_REWORK_INPUT'])
from fatovia.muse_package import issue,sha,manifest,write
row=[x for x in issue('2026-12-22')['pieces'] if x['slug']=='Escala'][0]
old_manifest=(p/'Escala/manifest.json').read_bytes()
assert sha(old_manifest)=='0e860f5e2c64edd7e6f8413a8ab0aab7c880999560f1a0698ada4da364a2ff19'
old=json.loads(old_manifest)
assert old==manifest(row,[p/'Escala/reel.mp4'])
r=row;plan=json.loads(Path('production/politizei/scenes/2026-12-22.json').read_text())
aligned,audit=json.loads((p/'Escala/captions.json').read_text());groups=edition_groups(aligned,plan['caption_starts'])
starts=json.loads((p/'Escala/direction.json').read_text())['cuts']
kinds=['opening','right','date','rest','hours','pay','limit','weekend','split','clock','five','agreement','checkrest','checkhours','checkpay','old','union','final']
assert len(starts)==len(kinds)
ts=[words[0]['start'] for _,words in groups]
hook=wrap(r['opening'],66,838)

def panel(im,lines,z,y,fade=1,center=True):
    if not lines:return
    layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer)
    width=max(font(z).getlength(l) for l in lines)
    assert width<=850 and y+50+len(lines)*(z+12)<=1510
    x=505 if center else 82;left=x-width/2-27 if center else x-24
    assert left>=48 and left+width+54<=970
    d.rounded_rectangle((left,y,left+width+54,y+42+len(lines)*(z+12)),radius=25,fill=(5,35,32,int(241*fade)))
    for j,line in enumerate(lines):
        color=(213,245,152) if z==66 and j==len(lines)-1 else (255,251,235)
        d.text((x,y+20+j*(z+12)+(z+12)//2),line,font=font(z),anchor='mm' if center else 'lm',fill=(*color,int(255*fade)))
    im.paste(layer,mask=layer.getchannel('A'))

def frame(t):
    j=bisect_right(starts,t)-1;im=scene(t,kinds[j],t-starts[j]);d=ImageDraw.Draw(im)
    d.rounded_rectangle((64,170,308,234),radius=30,fill='#082f2a')
    d.text((186,201),'@fato.via',font=font(38),anchor='mm',fill='#d2f593')
    if t<3.25:panel(im,hook,66,263,min(1,(3.25-t)*4),False)
    else:
        g=bisect_right(ts,t)-1
        if g>=0:
            current=spoken_at(groups[g][1],t);lines=wrap(current,53,836)
            if g and len(current.split())==1 and ts[g-1]>=3.25:
                prev=wrap(spoken_at(groups[g-1][1],t),53,836); lines=prev[-2:]+[current]
            assert len(lines)<=3
            panel(im,lines,53,258)
    return im
out=Path('video/Escala');out.mkdir(parents=True,exist_ok=True)
def sheet():
    montage=Image.new('RGB',(180*6,320*3))
    for j,t in enumerate(starts):
        im=frame(t+.65);montage.paste(im.resize((180,320),Image.Resampling.LANCZOS),(j%6*180,j//6*320))
        if j==0:im.save(out/'opening.jpg',quality=96)
    montage.save(out/'storyboard.jpg',quality=96)
    frame(0).save(out/'cover.jpg',quality=96)
sheet()
if '--sheet' in sys.argv:sys.exit()
target=out/'reel.mp4'
# Exact same AAC stream and timing, no new provider call or audio processing.
cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-i',str(p/'Escala/reel.mp4'),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',str(target)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    for n in range(1491):
        proc.stdin.write(frame(n/24).tobytes())
        if n%240==0:print('frame',n,flush=True)
if proc.returncode:raise ValueError('render failure')
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True)
write(row,[target])
(out/'captions.json').write_bytes((p/'Escala/captions.json').read_bytes())
(out/'direction.json').write_text(json.dumps(dict(hook=row['opening'],cuts=starts,word_count=len(aligned),duration=62.121,visual_refinement='edition_2026_12_22_refined',shots=kinds),ensure_ascii=False))
print('completed',target)

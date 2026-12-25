import bisect,hashlib,json,math,sys,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from visual_engine import scene,W,H
from fatovia.narration import payload,STYLE,validate_wav
from fatovia.reel_captions import timed_captions,phrase_groups
h=lambda raw:hashlib.sha256(raw).hexdigest()
base=Path('.')
D=json.loads((base/'scripts.json').read_text());STYLE_FULL=STYLE+' Read verbatim at 158 words per minute in Brazilian Portuguese.'
common_hook='Seu bebê nasceu. Cinco dias bastam?'
# locate exact word starts rather than estimate scene cuts from word count
SCENES={
 'A':[(0,0,'home_birth'),(0,'A partir','calendar10'),(1,0,'request'),(2,0,'timeline'),(3,0,'request'),(4,0,'money'),(5,0,'care'),(6,0,'closing')],
 'B':[(0,0,'return'),(0,'A partir','satchel'),(1,0,'calendar10'),(2,0,'timeline'),(3,0,'adoption'),(4,0,'payment_home'),(4,'em outros casos','request_direct'),(5,0,'time_choice'),(5,'quem volta','return'),(6,0,'question_close')],
 'C':[(0,0,'return'),(0,'A partir','satchel'),(1,0,'appointment'),(2,0,'five_work'),(2,'deixar outra pessoa','five_family'),(3,0,'together'),(4,0,'timeline'),(5,0,'adoption'),(6,0,'payment_home'),(6,'em outros casos','request_direct'),(7,0,'question_close')]
}
fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F={n:ImageFont.truetype(fontpath,n) for n in (36,38,42,46,48,55,62,64,66)}
def wrap(txt,sz,w=860):
 a=[]
 for word in txt.split():
  if not a or F[sz].getlength(a[-1]+' '+word)>w:a.append(word)
  else:a[-1]+=' '+word
 return a

def panel(im,txt,y,sz=48,accent=False):
 lines=wrap(txt,sz);assert len(lines)<=4,(txt,lines)
 box_w=max(F[sz].getlength(l) for l in lines)+48;assert box_w<=920
 line_h=sz+9;hh=len(lines)*line_h+34
 d=ImageDraw.Draw(im,'RGBA');x=540-box_w/2;d.rounded_rectangle((x,y,x+box_w,y+hh),radius=25,fill=(7,43,34,239))
 for j,l in enumerate(lines):d.text((540,y+17+j*line_h),l,font=F[sz],anchor='mt',fill='#d7eac4' if accent and j==len(lines)-1 else '#fff9ea')

def locate(lines,line,fragment):
 offset=sum(len(q.split()) for q in lines[:line]);
 if fragment==0:return offset
 words=lines[line].split();frag=fragment.lower().split()
 for j in range(len(words)-len(frag)+1):
  if [w.lower().strip(',.!?;:') for w in words[j:j+len(frag)]]==frag:return offset+j
 raise ValueError((line,fragment,lines[line]))
def render(variant):
 tag='S2' if variant=='C' else 'S1';lines=D[tag];script='\n'.join(lines);assert (base/f'{tag}.txt').read_text()==script
 fp,=(base/'voice'/tag).glob('*.wav');seal=json.loads(fp.with_suffix('.json').read_text());assert seal['voice']=='Algenib';assert seal['sha256']==h(fp.read_bytes());assert seal['request_sha256']==h(json.dumps(payload(script,STYLE_FULL),sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
 dur=validate_wav(fp.read_bytes())['duration_seconds'];raw=json.loads((base/'timing'/f'{tag}.json').read_text());words=[dict(start=a,end=b,text=c.strip()) for a,b,c in raw if a<b]
 aligned,audit=timed_captions(script,len(lines),words,dur);groups=phrase_groups(aligned);ts=[ws[0]['start'] for _,ws in groups]
 starts=[];kinds=[]
 for line,fragment,kind in SCENES[variant]:
  idx=locate(lines,line,fragment);st=next(a['start'] for a in aligned if a['reference_start']<=idx<=a['reference_end']);starts.append(st);kinds.append(kind)
 starts[0]=0
 if len(starts)>1:starts[1]=max(starts[1],3.25)
 # visual duplicate entries are permissible only when timing differs, prevent clipping or overlaps
 assert starts==sorted(set(starts)) and starts[-1]<dur
 out=base/'out'/variant;out.mkdir(parents=True,exist_ok=True)
 (out/'alignment.json').write_text(json.dumps({'audit':audit,'aligned':aligned,'audio_sha256':seal['sha256'],'script_sha256':h(script.encode()),'cut_points':starts,'scene_types':kinds},ensure_ascii=False))
 end=math.ceil((dur+.7)*24)/24
 def frame(t):
  i=max(0,bisect.bisect_right(starts,t)-1);kind=kinds[i];sd=(starts[i+1] if i+1<len(starts) else end)-starts[i]
  im=scene(kind,t-starts[i],sd,'explain' if variant=='A' else 'action')
  d=ImageDraw.Draw(im,'RGBA');d.rounded_rectangle((64,170,302,234),radius=30,fill=(7,43,34,245));d.text((183,202),'@fato.via',font=F[38],anchor='mm',fill='#d7eac4')
  if t<3.25:panel(im,common_hook,270,62,True)
  else:
   g=max(0,bisect.bisect_right(ts,t)-1);visible=' '.join(a['text'] for a in groups[g][1] if a['start']<=t)
   if visible and t<aligned[-1]['start']:
    size=46;lines=wrap(visible,size);y=1362-(len(lines)-1)*45;panel(im,visible,y,size)
  if t>=aligned[-1]['start']:
   panel(im,D[tag][-1],1120,46,True)
  if kind=='appointment':d=ImageDraw.Draw(im,'RGBA');d.rounded_rectangle((125,278,955,346),radius=20,fill=(247,241,222,240));d.text((540,312),'Se a consulta for no 7º dia…',font=F[38],anchor='mm',fill='#163a32')
  return im
 frame(0).save(out/'cover.jpg',quality=94)
 sheet=Image.new('RGB',(720,320*math.ceil(len(starts)/4)), '#163a32')
 for i,start in enumerate(starts):sheet.paste(frame(start+.40).resize((180,320)),(180*(i%4),320*(i//4)))
 sheet.save(out/'storyboard.jpg',quality=93)
 if '--test' in sys.argv:
  for a in aligned:frame(a['start'])
  print(variant,'PASS test',dur,audit,flush=True);return
 v=out/'reel.mp4';cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-framerate','24','-i','-','-i',str(fp),'-c:v','libx264','-profile:v','high','-level:v','4.0','-threads','2','-preset','veryfast','-crf','23','-pix_fmt','yuv420p','-r','24','-fps_mode','cfr','-af','loudnorm=I=-16:TP=-1.5:LRA=11,apad','-t',str(end),'-ar','48000','-c:a','aac','-b:a','96k','-movflags','+faststart',str(v)]
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
  for n in range(round(end*24)):proc.stdin.write(frame(n/24).tobytes())
 assert proc.returncode==0
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(v),'-f','null','-'],check=True)
 result={'variant':variant,'script':tag,'audio_sha256':seal['sha256'],'script_sha256':h(script.encode()),'video_sha256':h(v.read_bytes()),'duration':end,'bytes':v.stat().st_size,'publish_allowed':False}
 (out/'manifest.json').write_text(json.dumps(result,indent=2));print('DONE',result,flush=True)
if __name__=='__main__':render(sys.argv[1])

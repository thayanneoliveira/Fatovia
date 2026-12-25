from pathlib import Path
import json,re
from fatovia.reel_alignment import assess
from fatovia.narration import validate_wav
from fatovia.reel_captions import timed_captions
root=Path('timing');report={}
for tag in ('S1','S2'):
 p=root/(tag+'.json');raw=json.loads(p.read_text());base=json.loads((root/(tag+'-base.json')).read_text());(root/(tag+'-small.json')).write_text(json.dumps(raw,ensure_ascii=False));notes=[]
 if tag=='S1':
  # Two ASR models disagree on the sound of 'quem se'. Base recognized the exact words; neither its transcript nor the script supports 15 here.
  assert any(x[2].strip()=='15' and x[0]<6 for x in raw);assert [x[2].strip() for x in base[17:19]]==['quem','se']
  raw=raw[:17]+base[17:19]+raw[18:];notes.append('quem se: base ASR words at 5.54–5.92; primary ASR recognized 15 spuriously')
  assert raw[-2][2].strip()=='8.' and raw[-1][2].strip()=='9.';raw=raw[:-2];notes.append('trailing 8/9 absent in base ASR; both located inside 0.12s after last word, treated as ASR hallucination')
  for w in raw:
   if w[2].strip()=='1º':w[2]=' primeiro';notes.append('ordinal first normalized from 1º; base recognizes primeiro')
 else:
  # Base ASR recognized paternidade, where small confused it with a phrase.
  raw=base;notes.append('use base timestamps; base correctly recognizes salário paternidade')
 # Same speech with alternate written tokenization; preserve observed interval.
 merged=[];i=0
 while i<len(raw):
  if i+1<len(raw) and raw[i][2].strip() in ('licença','salário') and raw[i+1][2].strip().lower()=='paternidade':
   merged.append([raw[i][0],raw[i+1][1],raw[i][2]+'-paternidade']);notes.append('hyphenated spelling normalized with exact interval');i+=2
  else:merged.append(raw[i]);i+=1
 raw=merged
 # Preserve uncertainty where both models differ; independent listening still needed.
 s=Path(tag+'.txt').read_text();fp,=Path('voice',tag).glob('*.wav');dur=validate_wav(fp.read_bytes())['duration_seconds'];words=[dict(start=a,end=b,text=c.strip()) for a,b,c in raw if a<b];a=assess(s,len(s.splitlines()),words,dur);print(tag,a['reason'],a.get('ratio'),a.get('differences'));assert a['reason']=='accepted'
 aligned, audit=timed_captions(s,len(s.splitlines()),words,dur);report[tag]={'notes':notes,'assess':a,'caption_audit':audit};p.write_text(json.dumps(raw,ensure_ascii=False))
Path('asr_reconciliation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))

"""Private experiment contract: verification of comparable inputs, not an editorial gate."""
import json,hashlib
from pathlib import Path

def digest(value):return hashlib.sha256(value.encode()).hexdigest()

def validate(pack):
 if pack.get('publish_allowed') is not False:raise ValueError('private only')
 scripts=pack['scripts'];v=pack['variants'];facts=pack['facts'];
 if set(scripts)!={'S1','S2'} or set(v)!={'A','B','C'}:raise ValueError('incorrect experiment matrix')
 if v['A']['script']!=v['B']['script'] or v['A']['script']!='S1' or v['C']['script']!='S2':raise ValueError('A/B must share script')
 if v['B']['visual_style']!=v['C']['visual_style'] or v['A']['visual_style']==v['B']['visual_style']:raise ValueError('confounded comparison')
 for name,r in v.items():
  lines=scripts[r['script']];seen=[]
  for beat in r['beats']:
   i=beat['line'];assert isinstance(i,int) and 0<=i<len(lines)
   assert beat['line_text']==lines[i]
   assert all(f in facts for f in beat['facts'])
   assert beat['kind'] in ('fact','hypothesis','reflection','mixed')
   if beat['kind']=='hypothesis':assert 'Imagine' in lines[i] or beat.get('earlier_hypothesis') is True
   if r['visual_style']=='action':assert beat['action'] and beat['after'] and beat['intent']
   seen.append(i)
  if seen!=list(range(len(lines))):raise ValueError('uncovered line')
 # Common intro and closing; factual claims retained even as order changes.
 assert scripts['S1'][0]==scripts['S2'][0] and scripts['S1'][-1]==scripts['S2'][-1]
 assert set(f for b in v['A']['beats'] for f in b['facts'])==set(f for b in v['C']['beats'] for f in b['facts'])
 return {'script_hashes':{k:digest('\n'.join(a)) for k,a in scripts.items()},'variants':len(v),'facts':len(facts)}

if __name__=='__main__':print(json.dumps(validate(json.loads(Path('story_beats.json').read_text())),indent=2))

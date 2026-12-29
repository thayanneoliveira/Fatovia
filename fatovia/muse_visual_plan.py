"""Pure contract for a private data-driven hybrid Reel visual plan."""
import hashlib,re
LAYOUTS={'illustration','flow','steps','calendar','compare'}
SETTINGS={'street','park','bus','home','office','service_queue','service_counter','transit_entry','report_phone','public_record','worksite','civic_desk','clinic','town_square'}
ACTIONS={'wait','tap','ride','walk','consider','work'}
ID=re.compile(r'[a-z][a-z0-9_]{0,40}\Z')

def validate(plan,script):
    if plan.get('renderer')!='hybrid-2d' or plan.get('script_sha256')!=hashlib.sha256(script.encode()).hexdigest():
        raise ValueError('hybrid plan script mismatch')
    shots=plan.get('scenes'); specs=plan.get('visuals')
    if not isinstance(shots,list) or not 2<=len(shots)<=45 or not isinstance(specs,dict):raise ValueError('hybrid shots')
    positions=[]; keys=[]
    for shot in shots:
        if not isinstance(shot,list) or len(shot)!=3:raise ValueError('hybrid shot')
        pos,key,banner=shot
        if type(pos)!=int or not 0<=pos<len(script.split()) or not isinstance(key,str) or not ID.fullmatch(key) or banner!='':raise ValueError('hybrid shot fields')
        positions.append(pos);keys.append(key)
    if positions[0]!=0 or positions!=sorted(set(positions)) or set(keys)!=set(specs):raise ValueError('hybrid shot coverage')
    for key,s in specs.items():
        if not isinstance(s,dict) or s.get('layout') not in LAYOUTS or not isinstance(s.get('purpose'),str) or not 3<=len(s['purpose'])<=240:raise ValueError('hybrid purpose/layout')
        if s['layout']=='illustration':
            if set(s)!={'layout','purpose','setting','action','cast'} or s['setting'] not in SETTINGS or s['action'] not in ACTIONS or not isinstance(s['cast'],str) or not ID.fullmatch(s['cast']):raise ValueError('illustration fields')
        else:
            if set(s)!={'layout','purpose','labels'} or not isinstance(s['labels'],list) or not 2<=len(s['labels'])<=5 or any(not isinstance(x,str) or not 1<=len(x)<=48 or any(ord(c)<32 for c in x) for x in s['labels']):raise ValueError('diagram labels')
    return plan


def compile_author_plan(draft,script):
    """Resolve exact, unique script anchors into word offsets; no generated code."""
    if not isinstance(draft,dict) or set(draft)!={'shots','visuals'} or not isinstance(draft['shots'],list):
        raise ValueError('author visual plan schema')
    words=script.split(); shots=[]
    for item in draft['shots']:
        if not isinstance(item,dict) or set(item)!={'anchor','visual'} or not isinstance(item['anchor'],str):
            raise ValueError('author visual anchor')
        a=item['anchor'].split()
        if not 2<=len(a)<=18:raise ValueError('anchor length')
        # An exact phrase may end immediately before a punctuation mark.
        # Count both forms together so punctuation cannot hide ambiguity.
        positions=[]
        for i in range(len(words)-len(a)+1):
            span=words[i:i+len(a)]
            if span[:-1]!=a[:-1]:continue
            if span[-1]==a[-1] or (span[-1][-1] in ',.:;!?' and span[-1][:-1]==a[-1]):
                positions.append(i)
        if len(positions)!=1:raise ValueError('anchor missing or ambiguous')
        shots.append([positions[0],item['visual'],''])
    return validate({'renderer':'hybrid-2d','script_sha256':hashlib.sha256(script.encode()).hexdigest(),'scenes':shots,'visuals':draft['visuals']},script)

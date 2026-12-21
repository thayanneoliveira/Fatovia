"""Produce exact private manifests. No authorization implied by their presence."""
from pathlib import Path
import json,hashlib,sys,re
from datetime import date
from .muse_edition import load_day
from .engine import now_local
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(obj):return sha(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def issue(day):
    ed=load_day(date.fromisoformat(day))
    packet=json.loads(Path('production/politizei/issues',day+'.json').read_text())
    if not (packet['source_sha256']==ed['source_sha256'] and packet['publish_allowed'] is False and packet['date']==day and packet['author']=='Muse' and [r['name'] for r in packet['pieces']]==[r['name'] for r in ed['pieces']]):
        raise ValueError('stale source edition')
    override=Path('production/politizei/delivery',day+'.json')
    if override.exists():
        patch=json.loads(override.read_text())
        for row in packet['pieces']:
            if row['format']=='reel' and digest(row)==patch['original']:
                row.update(caption=patch['caption'],additional=patch['additional'])
    # A changed legislative stage invalidates only the affected Muse proof.
    holds=Path('production/politizei/problems',day+'.json')
    if holds.exists():
        record=json.loads(holds.read_bytes())
        if record['source_sha256']==ed['source_sha256']:
            for row in packet['pieces']:
                entry=record['pieces'].get(row['slug'])
                if entry and entry['name']==row['name']:
                    for problem in entry['problems']:
                        if problem not in row['problems']:
                            row['problems'].append(problem)
    return packet
def manifest(row,files):
    if (not re.fullmatch('[A-Za-z0-9_-]+',row['slug']) or row['publish_allowed'] is not False or row['problems'] or
        len(files)!={'carousel':7,'reel':1}[row['format']] or not row['claims']):raise ValueError('incomplete proof')
    hashes=[sha(p.read_bytes()) for p in files]
    if len(set(hashes))!=len(files):raise ValueError('duplicate')
    if row['format']=='reel':
        pinned=Path('data/muse_reel_requirements',row['day']+'.json')
        if pinned.exists():
            required=json.loads(pinned.read_bytes()).get(row['slug'])
            if required is not None and hashes!=[required]:
                raise ValueError('Reel media version not authorized')
    version=digest([row,hashes])
    ident=('reel:' if row['format']=='reel' else '')+'politizei-'+row['day']+'-'+row['slug'].lower()
    caption=row['caption'].strip()+'\n\nID editorial: '+ident+'/'+version[:14]
    if not 50<=len(caption)<=2200 or '—' in caption or '–' in caption:raise ValueError('caption invalid')
    return dict(id=ident,version=version[:14],caption=caption,media=hashes,piece=row)
def write(row,files):
    item=manifest(row,files)
    path=files[0].parent
    (path/'manifest.json').write_text(json.dumps(item,ensure_ascii=False,indent=2)+'\n')
    (path/'caption.txt').write_text(item['caption'])
    print(row['slug'],digest(item))
if __name__=='__main__':
    day=sys.argv[1]
    ed=issue(day)
    if len(sys.argv)==2:
        print(json.dumps(ed,ensure_ascii=False))
    else:
        for row in ed['pieces']:
            if row['format']!='carousel':continue
            path=Path(sys.argv[2])/row['slug']
            try:write(row,sorted(path.glob('*.jpg')))
            except ValueError as exc:print(row['slug'],str(exc))

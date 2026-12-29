"""Promote only exact independently reviewed Politizei artifacts. Never post here."""
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import json,re,shutil,subprocess
from .engine import TZ,now_local
from .muse_package import issue,manifest,sha
from .muse_sources import live
from .muse_proof_index import checked_record
from .muse_prepare import unchanged_origin
from . import multiformat as mf

def require(condition,reason):
    if not condition:raise ValueError(reason)

def independent(decision,row):
    if decision['reviewer']=='fatovia_supervisor':return True
    if decision['reviewer']!='independent_media_auditor':return False
    from .carousel_provider import MODEL
    docs=decision['documents']
    return (decision['model']==MODEL and type(decision['audit_run']) is int and decision['audit_run']>0
            and [d['url'] for d in docs]==[row['source']]+row.get('additional',[])
            and all(mf.valid_hash(d['version']) for d in docs) and len(decision['media_notes'])>90
            and len(decision['citations'])>=len(row['claims'])
            and all(c['claim'] and len(c['quote'])>=12 and 0<=c['document']<len(docs)
                    for c in decision['citations']))

# Apply only to new editions; never invalidate historical exact approvals.
def review_criteria(row):
    keys='facts stage caption media neutrality brand'.split()
    if row['format']=='reel':
        keys+=['audio','sync']
        if row['day']>='2026-12-23' or Path('production/politizei/rework',row['day']+'.json').is_file():
            keys+=['visual_story','visual_variety','edge_quality']
    return keys

def review(day,slug,now):
    require(re.fullmatch('[a-zA-Z0-9_-]+',slug),'slug')
    packet=issue(day)
    row,=[r for r in packet['pieces'] if r['slug']==slug]
    require(day==now.astimezone(TZ).date().isoformat()==row['day'] and
            unchanged_origin('.',day,slug,row['origin'],packet['source_sha256']),'edition')
    decision=json.loads(Path('data/muse_reviews',day,slug+'.json').read_bytes())
    when=datetime.fromisoformat(decision['checked_at'])
    keys=review_criteria(row)
    require(decision['decision']=='approved' and independent(decision,row)
            and when.tzinfo and when.astimezone(TZ).date().isoformat()==day and when<=now
            and type(decision['run_id']) is int and decision['run_id']>0
            and isinstance(decision['evidence'],str) and len(decision['evidence'].strip())>=40
            and all(decision['criteria'].get(k) is True for k in keys),'independent review')
    return row,decision

def paths(row,version):
    require(re.fullmatch('[0-9a-f]{14}',version),'version')
    if row['format']=='reel':
        return [Path('docs/media/reels',f"politizei-{row['day']}-{row['slug']}-{version}.mp4")]
    return [Path('docs/media/politizei',row['day'],row['slug'],version,f'{i:02}.jpg') for i in range(1,8)]

def reconstruct(row,decision,files):
    m=manifest(row,files)
    raw=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode()
    require(sha(raw)==decision['manifest_sha256'],'unreviewed bytes')
    if row['format']=='carousel':
        from PIL import Image
        for p in files:
            with Image.open(p) as img:
                require(img.format=='JPEG' and img.size==(1080,1350) and p.stat().st_size<=8000000,'JPEG')
                img.verify()
    else:
        require(0<files[0].stat().st_size<=mf.MAX_VIDEO,'video size')
        from .muse_video import measure
        measure(files[0])
    return m,raw

def creative_review(row,decision,m,now):
    """Muse's critique is independent of factual review; bind it to exact MP4.
    Only the new production flow requires it; historical receipts stay intact.
    """
    if row['format']!='reel' or row['day']<'2026-12-24':return
    path=Path('data/muse_creative_reviews',row['day'],row['slug']+'.json')
    try:receipt=json.loads(path.read_bytes())
    except OSError:raise ValueError('awaiting Muse full-video critique')
    checked=datetime.fromisoformat(receipt['checked_at'])
    require(receipt.get('schema')==1 and receipt.get('reviewer')=='Muse'
        and receipt.get('scope')=='complete_mp4' and receipt.get('decision')=='ready'
        and receipt.get('manifest_sha256')==decision['manifest_sha256']
        and receipt.get('video_sha256')==m['media'][0]
        and len(str(receipt.get('observations','')).strip())>=40
        and receipt.get('material_blockers')==[]
        and checked.tzinfo and checked.astimezone(TZ).date().isoformat()==row['day'] and checked<=now,
        'Muse critique missing, materially blocked or not bound to exact MP4')

def candidate(slug,now):
    day=now.astimezone(TZ).date().isoformat()
    row,d=review(day,slug,now)
    receipt=json.loads(Path('data/muse_ready',day,slug+'.json').read_bytes())
    require(receipt['run_id']==d['run_id'] and receipt['manifest_sha256']==d['manifest_sha256'],'receipt')
    files=paths(row,receipt['version'])
    m,_=reconstruct(row,d,files)
    require(m['version']==receipt['version'],'version mismatch')
    creative_review(row,d,m,now)
    item=dict(id=m['id'],version=m['version'],caption=m['caption'],format=row['format'],
              muse_slug=slug,status='ready',title=row['name'],summary_hash=row['origin'],
              evidence={'content_sha256':d['manifest_sha256']},source=row['source'])
    if row['format']=='reel':
        item.update(video_path=str(files[0]),video_sha256=m['media'][0],voice='Algenib',
                    visual_revision='V6',script_sha256=sha(row['script'].encode()))
    else:
        order=[p['slug'] for p in issue(day)['pieces'] if p['format']=='carousel']
        item.update(cards=list(map(str,files)),editorial_score=len(order)-order.index(slug))
    return item

ERRORS=(KeyError,TypeError,ValueError,OSError,AttributeError)
def valid(item,now):
    try:return item==candidate(item['muse_slug'],now)
    except ERRORS:return False

def ready(now):
    for path in sorted(Path('data/muse_ready',now.astimezone(TZ).date().isoformat()).glob('*.json')):
        try:yield candidate(path.stem,now)
        except ERRORS:continue

def problem_binding(ref,day,slug,source_sha256):
    path=f"production/politizei/problems/{day}.json"
    # ls-tree distinguishes an absent ledger from a failed read of an existing one.
    entry=subprocess.check_output(['git','ls-tree',ref,'--',path],timeout=10)
    if not entry:return None
    raw=subprocess.check_output(['git','show',ref+':'+path],timeout=10)
    data=json.loads(raw)
    require(data['source_sha256']==source_sha256 and isinstance(data['pieces'],dict),'invalid problem ledger')
    if slug not in data['pieces']:return None
    row=data['pieces'][slug]
    require(isinstance(row,dict) and isinstance(row.get('problems'),list),'invalid piece problems')
    return row

def current_head(item,now):
    try:
        subprocess.run(['git','fetch','--quiet','origin','main'],check=True,timeout=25)
        other=subprocess.run(['git','diff','--quiet','HEAD','FETCH_HEAD','--','intake/politizei',
            'production/politizei','data/muse_reviews','data/muse_creative_reviews','data/muse_ready','data/muse_reel_requirements','data/multiformat_experiment.json','data/muse_learning_pilot.json',
            'fatovia','data/state.json','docs/media/politizei','docs/media/reels','assets',
            ':(exclude,glob)production/politizei/problems/**'],timeout=10)
        if other.returncode!=0:return False
        day=now.astimezone(TZ).date().isoformat()
        slug=item['muse_slug']
        source_sha256=item['summary_hash']
        require(re.fullmatch('[a-zA-Z0-9_-]+',slug) and mf.valid_hash(source_sha256),'invalid problem binding')
        return problem_binding('HEAD',day,slug,source_sha256)==problem_binding('FETCH_HEAD',day,slug,source_sha256)
    except (*ERRORS,subprocess.SubprocessError):return False

def exact_document_receipt(row,d,now):
    """Reuse same-day independent source verification only for the identical proof.
    Older approvals without documentary context still require live retrieval.
    """
    try:
        when=datetime.fromisoformat(d['checked_at'])
        proof=checked_record('.',row)
        return (d['decision']=='approved' and d['reviewer']=='independent_media_auditor'
                and independent(d,row) and when.tzinfo
                and when.astimezone(TZ).date()==now.astimezone(TZ).date()
                and when<=now and row['day']==when.astimezone(TZ).date().isoformat()
                and all(d['criteria'].get(k) is True for k in review_criteria(row))
                and proof is not None and proof['run_id']==d['run_id']
                and proof['manifest_sha256']==d['manifest_sha256']
                and all(mf.valid_hash(doc['context_sha256']) and doc['context_scope'] in ('full','selected_complete_articles_and_windows')
                        for doc in d['documents']))
    except ERRORS:
        return False

def source_ok(item,now):
    row,d=review(now.astimezone(TZ).date().isoformat(),item['muse_slug'],now)
    # candidate reconstructs the approved bytes, manifest and Muse critique.
    require(item==candidate(item['muse_slug'],now),'unreviewed candidate')
    return exact_document_receipt(row,d,now) or live(row)

def promote(row,d,folder):
    files=[folder/'reel.mp4'] if row['format']=='reel' else sorted(folder.glob('*.jpg'))
    m,raw=reconstruct(row,d,files)
    require(raw==(folder/'manifest.json').read_bytes() and m['caption']==(folder/'caption.txt').read_text(),'artifact')
    creative_review(row,d,m,now_local())
    require(exact_document_receipt(row,d,now_local()) or live(row),'source unavailable')
    receipt=Path('data/muse_ready',row['day'],row['slug']+'.json')
    for src,dst in zip(files,paths(row,m['version']),strict=True):
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dst)
    receipt.parent.mkdir(parents=True,exist_ok=True)
    receipt.write_text(json.dumps(dict(version=m['version'],run_id=d['run_id'],manifest_sha256=d['manifest_sha256']))+'\n')

def download(row,d,folder):
    if d['reviewer']=='independent_media_auditor':
        audit=json.loads(subprocess.check_output(['gh','api','repos/{owner}/{repo}/actions/runs/'+str(d['audit_run'])]))
        require(audit['path']=='.github/workflows/muse-audit.yml' and audit['head_branch']=='main'
                and audit['conclusion']=='success','audit not completed')
    run=str(d['run_id'])
    reel=row['format']=='reel'
    info=json.loads(subprocess.check_output(['gh','api','repos/{owner}/{repo}/actions/runs/'+run]))
    workflow='muse-reel' if reel else 'muse-production'
    require(info['head_branch']=='main' and info['head_repository']['full_name'].lower()=='thayanneoliveira/fatovia'
            and info['event'] in ('push','workflow_dispatch','workflow_run')
            and info['path']==f'.github/workflows/{workflow}.yml','untrusted source')
    subprocess.run(['gh','run','download',run,'-n','exact-reel' if reel else 'exact-carousels','-D',folder],check=True)
    promote(row,d,Path(folder,row['slug']))

if __name__=='__main__':
    now=now_local()
    day=now.date().isoformat()
    for file in Path('data/muse_reviews',day).glob('*.json'):
        try:
            if json.loads(file.read_text())['decision']!='approved':continue
            row,d=review(day,file.stem,now)
            try:
                candidate(file.stem,now)
                continue
            except ERRORS:pass
            with TemporaryDirectory() as folder:download(row,d,folder)
            print('Verified',candidate(file.stem,now)['id'])
        except Exception as exc:
            print('::warning::',file.stem,type(exc).__name__,str(exc)[:150])


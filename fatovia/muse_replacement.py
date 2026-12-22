"""Exact owner-directed replacement. No deletion and no Meta send here.

A verified withdrawn publication is moved only alongside a new eligible
reservation. Keep the original receipt for audit. An unavailable Meta history
or mismatched manifest never permits replacement.
"""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import json,re
from .engine import TZ

def pending(state,now,*,candidate,eligible,account_history,request=None):
    day=now.astimezone(TZ).date().isoformat()
    try:
        if request is None:
            path=Path('data/muse_replacements',day+'.json')
            if not path.is_file():return None
            request=json.loads(path.read_bytes())
        oldv,newv=request['old_version'],request['new_version']
        old_mid=str(request['old_media_id'])
        old_digest,new_digest=request['old_manifest_sha256'],request['new_manifest_sha256']
        slug=request['slug'];ident=request['id']
        if not (request['schema']==1 and request['decision']=='owner_requested_visual_replacement'
                and request['day']==day and re.fullmatch('[A-Za-z0-9_-]+',slug)
                and ident=='reel:politizei-'+day+'-'+slug.lower()
                and oldv!=newv and all(re.fullmatch('[a-f0-9]{14}',v) for v in [oldv,newv])
                and all(re.fullmatch('[a-f0-9]{64}',v) for v in [old_digest,new_digest])
                and old_mid.isdigit()):return None
        expires=datetime.fromisoformat(request['expires_at'])
        if expires.tzinfo is None or not now<expires:return None
        matches=[p for p in state['published'] if p['id']==ident]
        exact=lambda p:(p['id']==ident and p['version']==oldv and str(p.get('media_id'))==old_mid
                        and p.get('evidence_sha256')==old_digest)
        old=None
        if matches:
            if len(matches)!=1 or not exact(matches[0]):return None
            old=matches[0]
        elif not any(exact(p) and p.get('replacement_manifest_sha256')==new_digest
                     for p in state.get('withdrawn_publications',[])):return None
        item=candidate(slug,now)
        if not (item['id']==ident and item['version']==newv and item['format']=='reel'
                and item['muse_slug']==slug and item['evidence']['content_sha256']==new_digest):return None
        trial=deepcopy(state)
        if old:
            trial['published']=[p for p in trial['published'] if not exact(p)]
            trial.setdefault('withdrawn_publications',[]).append({
                **old,'withdrawn_verified_at':now.isoformat(),'reason':'owner_requested_visual_replacement',
                'replacement_version':newv,'replacement_manifest_sha256':new_digest})
        if not eligible(trial,item,now):return None
        # This callback provides a verified account and complete recent history.
        history=account_history()
        if not isinstance(history,list) or any(not isinstance(m,dict) for m in history):return None
        prefix='ID editorial: '+ident+'/'
        if any(str(m.get('id'))==old_mid or any(line.startswith(prefix) and line!=prefix+newv
                    for line in (m.get('caption') or '').splitlines()) for m in history):return None
        state.update(trial)
        return item
    except (KeyError,ValueError,TypeError,AttributeError,OSError):
        return None

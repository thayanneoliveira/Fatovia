"""Read-only event continuation for the authorized 2+2 publication pilot.

A durable successful Meta receipt may wake the existing publisher once for
another exact eligible item. No Meta call, mutation, retry or new schedule.
"""
import json,sys
from datetime import datetime
from .engine import TZ,now_local,load
from . import publisher as pub
from . import multiformat as mf
from . import muse_release as muse
from .muse_pilot import pilot_edition
from .politizei import accepts

def next_reviewed(state,now,result):
    if not pilot_edition(now.astimezone(TZ).date()) or not mf.mode(now):
        return []
    if state.get('publishing') or (state.get('replacement_request') or {}).get('status') in ('awaiting_deletion','deletion_verified'):
        return []
    action=result.get('action')
    if action in ('published','recovered'):
        ids=[result.get('media_id')]
    elif action=='recovered_held':
        ids=result.get('media_ids')
    else:return []
    if not isinstance(ids,list) or not ids or any(not isinstance(mid,str) or not mid for mid in ids):
        return []
    day=now.astimezone(TZ).date().isoformat()
    items=list(muse.ready(now))
    if len({i['id'] for i in items})!=len(items):return []
    # Only exact current-day Muse receipts can initiate continuation.
    confirmed=False
    for mid in ids:
        matches=[p for p in state.get('published',[]) if p.get('media_id')==mid]
        if len(matches)!=1:return []
        p=matches[0]
        try:
            when=datetime.fromisoformat(p['published_at'].replace('Z','+00:00'))
            if when.tzinfo is None or when.astimezone(TZ).date().isoformat()!=day or when>now:
                return []
        except (KeyError,TypeError,ValueError):return []
        if any((i['id'],i['version'])==(p['id'],p['version']) for i in items):
            confirmed=True
    if not confirmed:return []
    published={p['id'] for p in state.get('published',[])}
    return [i['id'] for i in items
            if i.get('muse_slug') and i['id'] not in published
            and mf.allowed(state,i,now)
            and (mf.reel_qualified(i) if mf.kind(i)=='reel' else pub.qualified(i,now))
            and accepts(i,now)]

if __name__=='__main__':
    try:
        result=json.load(sys.stdin)
        ids=next_reviewed(load(pub.STATE_PATH),now_local(),result)
        print(json.dumps({'continue':bool(ids),'eligible':ids}))
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        print(json.dumps({'continue':False,'eligible':[]}))

"""Rehearse a reviewed Reel against live media and an isolated Meta double."""
import json, os
from datetime import timedelta
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch,Mock
from . import publisher as pub
from .engine import now_local
from .politizei import accepts
from .muse_release import ready

def test_delivery():
    today=now_local()
    reels=[r for r in ready(today) if r['format']=='reel']
    if not reels:
        print('Pending independent Reel receipt')
        return
    state=json.loads(Path('data/state.json').read_bytes())
    if state.get('publishing'):raise RuntimeError('open transaction')
    if len({r['id'] for r in reels})!=len(reels):
        raise ValueError('duplicate reviewed Reel identity')
    published={p['id'] for p in state['published']}
    pending=[item for item in reels if item['id'] not in published]
    if not pending:
        print('Already published')
        return
    # Every pending version must independently pass the exact same trial
    # against real persisted history. Simulated posts never consume the
    # sibling's real quota or change its selection state.
    for item in pending:
        test_item(item,deepcopy(state),today)

def test_item(item,state,now):
    from .muse_video import measure
    print('Measured from approved MP4',measure(Path(item['video_path'])))
    client=Mock()
    client.existing.return_value=None
    client.create.return_value='LOCAL_CONTAINER'
    client.publish.return_value='LOCAL_ID'
    client.permalink.return_value=None
    cfg=dict(enabled=True,ig_id='1',token='ISOLATED_TEST_ONLY')
    with patch.object(pub,'MetaClient',return_value=client),patch.object(pub,'save'),patch.object(pub.muse,'current_head',return_value=True),patch.dict(os.environ,{'FATOVIA_EXACT_REEL_TARGET':item['id']}):
        assert pub.prepare(state,now,cfg,editorial=accepts)['action']=='prepared'
        assert pub.media_item(state)==item
        assert not pub.mf.allowed(state,dict(item,caption='mutated'),now)
        assert pub.stage_delivery(state,now,cfg,client)['action']=='staged'
        payload=client.create.call_args.args[0]
        assert payload['thumb_offset']==0 and payload['caption']==item['caption']
        assert pub.publish_staged(state,now,cfg,client,clock=lambda:now)['action']=='published'
        client.publish.assert_called_once_with('LOCAL_CONTAINER')
        assert sum(p['id']==item['id'] and p['version']==item['version'] for p in state['published'])==1
        # Exact target must never be sent twice. Other eligible pieces are
        # independent and must not make this Reel-specific trial fail.
        assert pub.prepare(state,now+timedelta(minutes=1),cfg,editorial=accepts)['action']=='idle'
        with patch.dict(os.environ,{'FATOVIA_EXACT_REEL_TARGET':''}):
            result=pub.prepare(state,now+timedelta(minutes=1),cfg,editorial=accepts)
            if result['action']=='prepared':assert result['id']!=item['id']
            else:assert result['action']=='idle'
        client.publish.assert_called_once_with('LOCAL_CONTAINER')
        print('SIMULATION OK',item['id'],item['version'],'source and hosted MP4 live, Meta mocked, no external POST')
if __name__=='__main__':test_delivery()

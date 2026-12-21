"""Rehearse a reviewed Reel against live media and an isolated Meta double."""
import argparse
import json
from copy import deepcopy
import os
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch,Mock
from . import publisher as pub
from .engine import now_local
from .politizei import accepts
from .muse_release import ready

def test_delivery(expected_version=None):
    today=now_local()
    reels=[r for r in ready(today) if r['format']=='reel']
    if not reels:
        return {'status':'not_tested','reason':'missing_independent_reel_receipt'}
    item,=reels
    if expected_version and item['version']!=expected_version:
        return {'status':'not_tested','reason':'unexpected_version','version':item['version']}
    identity={k:item[k] for k in ('id','version')}
    state=json.loads(Path('data/state.json').read_bytes())
    if state.get('publishing'):raise RuntimeError('open transaction')
    if any(p['id']==item['id'] for p in state['published']):
        return {'status':'not_tested','reason':'already_published',**identity}
    now=today.replace(hour=14,minute=37,second=0)
    client=Mock()
    client.existing.return_value=None
    client.create.return_value='LOCAL_CONTAINER'
    client.publish.return_value='LOCAL_ID'
    client.permalink.return_value=None
    initial=deepcopy(state)
    cfg=dict(enabled=True,ig_id='1',token='ISOLATED_TEST_ONLY')
    with patch.object(pub,'MetaClient',return_value=client),patch.object(pub,'save'),patch.object(pub.muse,'current_head',return_value=True) as unchanged:
        assert pub.prepare(state,now,cfg,editorial=accepts)['action']=='prepared'
        assert pub.media_item(state)==item
        assert not pub.mf.allowed(state,dict(item,caption='mutated'),now)
        assert pub.stage_delivery(state,now,cfg,client)['action']=='staged'
        payload=client.create.call_args.args[0]
        assert payload['thumb_offset']==0 and payload['caption']==item['caption']
        assert pub.publish_staged(state,now,cfg,client,clock=lambda:now)['action']=='published'
        client.publish.assert_called_once_with('LOCAL_CONTAINER')
        assert pub.prepare(state,now+timedelta(minutes=1),cfg,editorial=accepts)['action']=='idle'
        # Replay the final stage from a staged checkpoint if the live release changed.
        # This tests the publisher's own guard; it must not issue a second POST.
        unchanged.return_value=False
        client.reset_mock()
        assert pub.prepare(initial,now,cfg,editorial=accepts)['action']=='prepared'
        assert pub.stage_delivery(initial,now,cfg,client)['action']=='staged'
        blocked=pub.publish_staged(initial,now,cfg,client,clock=lambda:now)
        assert blocked['action']=='isolated' and blocked['phase']=='changed_release'
        client.publish.assert_not_called()
    return {'status':'simulated',**identity,'thumb_offset':0,
            'checks':['exact_review','live_sources','live_hosted_mp4','one_simulated_send',
                      'no_duplicate','changed_release_blocked'],
            'meta':'simulated','published':False}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-proof',action='store_true')
    parser.add_argument('--expect-version')
    args=parser.parse_args(argv)
    result=test_delivery(args.expect_version)
    print(json.dumps(result,ensure_ascii=False,sort_keys=True))
    if summary:=os.getenv('GITHUB_STEP_SUMMARY'):
        with open(summary,'a',encoding='utf-8') as f:
            f.write('### Ensaio do Reel (Meta simulada)\n\n')
            f.write('Resultado: **'+result['status']+'**.\n\n')
            f.write('```json\n'+json.dumps(result,ensure_ascii=False,indent=2)+'\n```\n')
    return int((args.require_proof or args.expect_version) and result['status']!='simulated' or False)

if __name__=='__main__':raise SystemExit(main())

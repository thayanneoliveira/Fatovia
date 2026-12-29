"""Exact per-Reel trial; no actual Meta calls or state mutations."""
import json,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
from fatovia import muse_trial as trial

class TrialMultiple(unittest.TestCase):
    def test_two_pending_separate_state(self):
        self.case([])
    def test_published_sibling_not_retrialed(self):
        self.case([{'id':'r1','version':'old'}])
    def test_all_published_are_skipped(self):
        self.case([{'id':'r1'},{'id':'r2'}])
    def case(self,published):
        now=datetime.now(timezone.utc)
        reels=[dict(format='reel',id='r1',version='v1'),dict(format='reel',id='r2',version='v2')]
        state=dict(published=published,pending=[],publishing=None)
        calls=[]
        def exercise(item,snapshot,stamp):
            self.assertEqual(snapshot,state)
            self.assertEqual(stamp,now)
            self.assertIsNot(snapshot,state)
            snapshot['published'].append(item)
            snapshot['publishing']={'id':item['id']}
            calls.append(item)
        with tempfile.TemporaryDirectory() as t:
            f=Path(t,'state.json');f.write_text(json.dumps(state));before=f.read_bytes()
            with patch.object(trial,'Path',return_value=f),patch.object(trial,'ready',return_value=iter(reels)),patch.object(trial,'now_local',return_value=now),patch.object(trial,'test_item',side_effect=exercise):
                trial.test_delivery()
            self.assertEqual(f.read_bytes(),before)
        self.assertEqual(calls,[r for r in reels if r['id'] not in {p['id'] for p in published}])
    def test_open_transaction_and_duplicate_fail_closed(self):
        reel=dict(format='reel',id='r1',version='v1')
        for publishing,reels,err in (({'id':'other'},[reel],RuntimeError),(None,[reel,reel],ValueError)):
            with tempfile.TemporaryDirectory() as t:
                f=Path(t,'state.json');f.write_text(json.dumps(dict(published=[],publishing=publishing)))
                with patch.object(trial,'Path',return_value=f),patch.object(trial,'ready',return_value=iter(reels)),patch.object(trial,'test_item') as exercise:
                    with self.assertRaises(err):trial.test_delivery()
                    exercise.assert_not_called()

import json
import subprocess
import unittest
from datetime import datetime
from unittest.mock import patch

from fatovia import muse_release as muse

NOW=datetime.fromisoformat("2026-12-22T11:00:00-03:00")
HASH="a"*64
ITEM={"muse_slug":"Bets","summary_hash":HASH}
PATH="production/politizei/problems/2026-12-22.json"


class MuseCurrentHeadTests(unittest.TestCase):
    def current(self, before=None, after=None, diff=0):
        versions={"HEAD":before,"FETCH_HEAD":after}

        def read(argv, **_kwargs):
            if argv[1]=="ls-tree":
                self.assertEqual(argv[-1],PATH)
                return b"entry" if versions[argv[2]] is not None else b""
            if argv[1]=="show":
                ref,path=argv[2].split(":",1)
                self.assertEqual(path,PATH)
                raw=versions[ref]
                if isinstance(raw,Exception):raise raw
                return raw if isinstance(raw,bytes) else json.dumps(raw).encode()
            self.fail(str(argv))

        def run(argv, **_kwargs):
            if argv[1]=="diff":
                self.assertIn("data/state.json",argv)
                self.assertIn("docs/media/reels",argv)
                self.assertIn("data/muse_ready",argv)
                self.assertIn(":(exclude,glob)production/politizei/problems/**",argv)
                return subprocess.CompletedProcess(argv,diff)
            self.assertEqual(argv[1],"fetch")
            return subprocess.CompletedProcess(argv,0)

        with patch.object(muse.subprocess,"run",side_effect=run),patch.object(muse.subprocess,"check_output",side_effect=read):
            return muse.current_head(ITEM,NOW)

    def test_unrelated_piece_holds_do_not_interrupt_exact_send(self):
        self.assertTrue(self.current(after={"source_sha256":HASH,"pieces":{"BRB":{"problems":["changed"]}}}))

    def test_own_hold_revision_source_and_other_protected_inputs_fail_closed(self):
        self.assertFalse(self.current(after={"source_sha256":HASH,"pieces":{"Bets":{"problems":["changed"]}}}))
        self.assertFalse(self.current(after={"source_sha256":"b"*64,"pieces":{}}))
        self.assertFalse(self.current(diff=1))
        self.assertFalse(self.current(diff=128))

    def test_bad_or_unreadable_problem_ledger_fails_closed(self):
        self.assertFalse(self.current(after=b'not json'))
        self.assertFalse(self.current(after={"source_sha256":HASH,"pieces":{"Bets":None}}))
        self.assertFalse(self.current(after=subprocess.CalledProcessError(128,["git","show"])))

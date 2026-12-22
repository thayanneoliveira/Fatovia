"""Production publisher + real JSON checkpoints, with an offline Meta transport."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import requests
from fatovia import publisher as pub
from test_multiformat import REEL
from test_publisher import item


class MetaReplay:
    """Records the destination side separately from the bot's transaction."""
    def __init__(self, path, failure=None):
        self.path=path
        self.failure=failure
        self.containers={}
        self.sends=0
        self.visible=True

    def request(self, method, url, *, params=None, data=None, **kwargs):
        if not url.startswith("https://graph.instagram.com/v25.0/"):
            raise AssertionError("unexpected network destination")
        endpoint=url.rsplit("/",1)[-1]
        if (method,endpoint)==("GET","me"):
            payload={"user_id":"123","username":pub.TARGET_USERNAME}
        elif (method,endpoint)==("GET","media"):
            payload={"data":json.loads(self.path.read_text()) if self.visible else []}
        elif (method,endpoint)==("POST","media"):
            cid=str(1000+len(self.containers))
            self.containers[cid]=data
            payload={"id":cid}
        elif (method,endpoint)==("POST","media_publish"):
            self.sends+=1
            row={"id":"9001","caption":self.containers[data["creation_id"]]["caption"],
                 "permalink":"https://example.invalid/simulated/9001"}
            rows=json.loads(self.path.read_text())
            self.path.write_text(json.dumps(rows+[row]))
            if self.failure=="disconnect":
                raise requests.ConnectionError("simulated accepted request, lost reply")
            if self.failure=="malformed":
                response=requests.Response()
                response.status_code=200
                response._content=b"not a JSON acknowledgement"
                return response
            payload={"id":row["id"]}
        elif method=="GET" and endpoint in self.containers:
            payload={"status_code":"FINISHED"}
        elif (method,endpoint)==("GET","9001"):
            payload=json.loads(self.path.read_text())[0]
        else:
            raise AssertionError((method,endpoint))
        response=requests.Response()
        response.status_code=200
        response._content=json.dumps(payload).encode()
        return response


class PublicationFailureReplay(unittest.TestCase):
    def scenario(self, fmt, case):
        now=datetime.fromisoformat(f"2026-12-10T{('14' if fmt=='reel' else '11')}:43:00-03:00")
        later=now.replace(minute=46)
        cfg={"enabled":True,"token":"simulation-only","ig_id":"123","base":"https://graph.instagram.com/v25.0"}
        subject=dict(REEL) if fmt=="reel" else item()
        # No production item, reviews, Meta account, or media bytes are used.
        state={"pending":[],"reel_pending":[],"published":[],"publishing":None}
        state["reel_pending" if fmt=="reel" else "pending"].append(subject)
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
            tmp=Path(tmp)
            api=MetaReplay(tmp/"destination.json",case)
            api.path.write_text("[]")
            checkpoint=tmp/"state.json"
            pub.save(checkpoint,state)
            for obj, key, replacement in (
                (pub,"STATE_PATH",checkpoint),
                (pub,"config",lambda:cfg),
                (pub,"qualified",lambda *a:True),
                (pub,"approved",lambda *a:True),
                (pub,"verify_hosted",lambda *a:True),
                (pub,"verify_media",lambda *a,**k:None),
                (pub.mf,"verify_reel_hosted",lambda *a,**k:True),
                (pub.mf,"allowed",lambda state,rec,stamp:pub.mf.quota(state,stamp,fmt,rec)),
                (pub.mf,"blocked_item",pub.mf.blocked_item),
                (pub,"isolate_rejected",lambda *a:[]),
            ):
                stack.enter_context(patch.object(obj,key,replacement))
            # Replay the transport after an editorial admission, with synthetic items.
            stack.enter_context(patch("fatovia.politizei.accepts",return_value=True))
            # Retain the production MetaClient and prevent all external transport.
            stack.enter_context(patch("requests.sessions.Session.request",side_effect=api.request))
            stack.enter_context(patch.dict(os.environ,{},clear=True))
            def saved():
                return pub.load(checkpoint)
            def cli(cmd, times, fail=False):
                printed=io.StringIO()
                with patch("sys.argv",["publisher",cmd]),patch.object(pub,"now_local",side_effect=times),contextlib.redirect_stdout(printed):
                    if fail:
                        with self.assertRaises(SystemExit):pub.main()
                    else:
                        pub.main()
                return json.loads(printed.getvalue())
            def stage():
                # Explicitly supply the simulated external source adapter.
                return pub.stage_delivery(saved(),now,cfg,source_check=lambda _:True)
            self.assertEqual(cli("prepare",[now])["action"],"prepared")
            if case=="pre_checkpoint":
                self.assertTrue(cli("prepare",[now]).get("resumed"))
                self.assertEqual(api.sends,0)
            if case=="resume_once":
                self.assertTrue(cli("prepare",[now]).get("resumed"))
                self.assertEqual(cli("prepare",[now])["action"],"reconcile")
                self.assertEqual(api.sends,0)
                return
            self.assertEqual(stage()["action"],"staged")
            self.assertEqual(len(api.containers),1 if fmt=="reel" else 8)
            self.assertEqual(api.sends,0)
            durable=saved()
            if case=="deadline":
                result=cli("publish_staged",[now,later])
                self.assertEqual(result.get("phase"),"window_elapsed_after_ready")
                self.assertEqual(api.sends,0)
                self.assertEqual(saved()["published"],[])
                return
            if case=="staged_unknown":
                # A restarted runner can only see the durable publish_pending receipt.
                # No remote marker is NOT proof that it is safe to send.
                self.assertEqual(cli("prepare",[now])["action"],"reconcile")
                self.assertEqual(cli("reconcile",[now])["kind"],"uncertain")
                self.assertEqual(api.sends,0)
                self.assertTrue(pub.mf.blocked_item(saved(),subject,later))
                return
            lost=case in ("disconnect","malformed")
            result=cli("publish_staged",[now,now],fail=lost)
            self.assertEqual(result["action"],"blocked" if lost else "published")
            if case=="malformed":
                self.assertEqual(result.get("code"),"meta_invalid_json")
            if lost:
                # Drop the bot's unpushed files, as if the runner died. Keep the external effect.
                pub.save(checkpoint,durable)
                self.assertEqual(cli("prepare",[now])["action"],"reconcile")
                if case=="disconnect":
                    api.visible=False
                    self.assertEqual(cli("reconcile",[now])["kind"],"uncertain")
                    api.visible=True
                    self.assertEqual(cli("prepare",[now])["action"],"recovered_held")
                else:
                    self.assertEqual(cli("reconcile",[now])["action"],"recovered")
            self.assertEqual(cli("prepare",[now])["action"],"idle")
            self.assertEqual(len(saved()["published"]),1)
            self.assertEqual(saved()["published"][0]["media_id"],"9001")
            self.assertEqual(api.sends,1)
            self.assertEqual(len(json.loads(api.path.read_text())),1)

    def test_simulated_reel_and_carousel(self):
        for fmt in ("carousel","reel"):
            for case in ("normal","pre_checkpoint","resume_once","disconnect","malformed","staged_unknown","deadline"):
                with self.subTest(format=fmt,case=case):
                    self.scenario(fmt,case)

    def test_two_supervisors_replay_exact_muse_reel_without_duplicate(self):
        from fatovia.politizei import accepts
        now=datetime.fromisoformat("2026-12-21T14:25:00-03:00")
        cfg={"enabled":True,"token":"simulation-only","ig_id":"123","base":"https://graph.instagram.com/v25.0"}
        for failure in (None,"disconnect"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as folder, contextlib.ExitStack() as stack:
                tmp=Path(folder)
                api=MetaReplay(tmp/"destination.json",failure)
                api.path.write_text("[]")
                checkpoint=tmp/"state.json"
                history=[x for x in pub.load(pub.STATE_PATH)["published"]
                         if datetime.fromisoformat(x["published_at"])<now.replace(hour=0,minute=0)]
                pub.save(checkpoint,{"pending":[],"reel_pending":[],"published":history,"publishing":None})
                stack.enter_context(patch.object(pub,"STATE_PATH",checkpoint))
                stack.enter_context(patch.object(pub.muse,"source_ok",return_value=True))
                stack.enter_context(patch.object(pub.muse,"current_head",return_value=True))
                stack.enter_context(patch.object(pub.mf,"verify_reel_hosted",return_value=True))
                stack.enter_context(patch("requests.sessions.Session.request",side_effect=api.request))
                stack.enter_context(patch.dict(os.environ,{"FATOVIA_EXACT_REEL_TARGET":"reel:politizei-2026-12-21-imposto"},clear=True))
                def current():return pub.load(checkpoint)
                result=pub.prepare(current(),now,cfg,editorial=accepts)
                self.assertEqual((result["action"],result["id"],result["version"]),
                                 ("prepared","reel:politizei-2026-12-21-imposto","6b9f4feb464a9d"))
                self.assertEqual(pub.stage_delivery(current(),now,cfg)["action"],"staged")
                durable=current()
                if failure:
                    with self.assertRaises(requests.ConnectionError):
                        pub.publish_staged(current(),now,cfg,clock=lambda:now)
                    # Simulate process loss after Meta accepted. Only staged state survived.
                    pub.save(checkpoint,durable)
                    self.assertEqual(pub.prepare(current(),now,cfg,editorial=accepts)["action"],"reconcile")
                    self.assertEqual(pub.reconcile(current(),now,cfg)["action"],"recovered")
                else:
                    self.assertEqual(pub.publish_staged(current(),now,cfg,clock=lambda:now)["action"],"published")
                # The second run (GitHub's fatovia-state lock) reads the newly durable state.
                self.assertEqual(pub.prepare(current(),now,cfg,editorial=accepts)["action"],"idle")
                self.assertEqual(api.sends,1)
                self.assertEqual(len(json.loads(api.path.read_text())),1)

    def test_muse_carousel_flexible_time_and_single_download_per_card(self):
        from fatovia.politizei import accepts
        from unittest.mock import Mock
        now=datetime.fromisoformat("2026-12-21T20:25:00-03:00")
        cfg={"enabled":True,"token":"simulation-only","ig_id":"123","base":"https://graph.instagram.com/v25.0"}
        with tempfile.TemporaryDirectory() as folder,contextlib.ExitStack() as stack:
            checkpoint=Path(folder)/"state.json"
            api=MetaReplay(Path(folder)/"destination.json")
            api.path.write_text("[]")
            history=[x for x in pub.load(pub.STATE_PATH)["published"] if datetime.fromisoformat(x["published_at"])<now.replace(hour=17)]
            pub.save(checkpoint,{"published":history,"pending":[],"reel_pending":[],"publishing":None})
            stack.enter_context(patch.object(pub,"STATE_PATH",checkpoint))
            stack.enter_context(patch.object(pub.muse,"source_ok",return_value=True))
            stack.enter_context(patch.object(pub.muse,"current_head",return_value=True))
            stack.enter_context(patch("requests.sessions.Session.request",side_effect=api.request))
            current=lambda:pub.load(checkpoint)
            # Isolate this reviewed item; other eligible Muse pieces are independent.
            editorial=lambda item,when: item.get("muse_slug")=="Bets" and accepts(item,when)
            # Same BRT day, deliberately outside any legacy window.
            now=now.replace(hour=19,minute=58)
            self.assertEqual(pub.prepare(current(),now,cfg,editorial=editorial)["action"],"prepared")
            now=now.replace(hour=20,minute=1)
            self.assertTrue(pub.prepare(current(),now,cfg,editorial=editorial)["resumed"])
            candidate=pub.media_item(current())
            self.assertEqual(candidate["muse_slug"],"Bets")
            urls=pub.public_urls(candidate)
            raw={url:Path(path).read_bytes() for url,path in zip(urls,candidate["cards"],strict=True)}
            for bad in (dict(status_code=302),dict(content=b"bad"),dict(headers={"content-type":"text/html"})):
                params=dict(status_code=200,headers={"content-type":"image/jpeg"},content=raw[urls[0]])
                params.update(bad)
                broken=Mock()
                broken.get.return_value=Mock(**params)
                with self.assertRaises(pub.PublicationError):pub.verify_muse_cards(candidate,urls,broken)
            http=Mock()
            http.get.side_effect=lambda url,**kw:Mock(status_code=200,headers={"content-type":"image/jpeg"},content=raw[url])
            self.assertEqual(pub.stage_delivery(current(),now,cfg,http=http)["action"],"staged")
            self.assertEqual(http.get.call_count,7)
            http.head.assert_not_called()
            self.assertEqual(pub.publish_staged(current(),now,cfg,clock=lambda:now)["action"],"published")
            self.assertEqual(pub.prepare(current(),now,cfg,editorial=editorial)["action"],"idle")
            self.assertEqual(api.sends,1)

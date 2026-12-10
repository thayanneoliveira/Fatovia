import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

import requests
from fallback import Journal,ProviderError,cloudflare_json


class ReplayTests(unittest.TestCase):
    def test_restart_keeps_packet_and_preserves_budget(self):
        for fmt,cap in (("reel",2),("carousel",1)):
            with self.subTest(fmt=fmt), TemporaryDirectory() as tmp:
                path=Path(tmp)/"checkpoint.sqlite"
                j=Journal(path); packet={"source":"camara:123","version":"abc","verified_text":["D1"]}
                key=j.enqueue(fmt,packet,200,0)
                provider=Mock(side_effect=ProviderError("provider_http_error",503))
                backup=Mock(return_value={"draft":"preview only"})
                validate=Mock(return_value={"draft":"preview only","publish_allowed":False})
                args=dict(gemini=provider,backup=backup,validate=validate,source_still_exact=lambda p:p==packet,
                          budget_ok=lambda _:True,jitter=lambda:0)
                self.assertEqual(j.tick(key,0,**args),"deferred_503")
                self.assertEqual(Journal(path).enqueue(fmt,packet,210,1),key)
                self.assertEqual(Journal(path).tick(key,1,**args),"nothing_due")
                if fmt=="reel":
                    self.assertEqual(Journal(path).tick(key,15,**args),"deferred_503")
                self.assertEqual(Journal(path).tick(key,56,**args),"pending_independent_review")
                self.assertEqual(Journal(path).tick(key,57,**args),"nothing_due")
                self.assertFalse(json.loads(Journal(path).read(key)["output"])["publish_allowed"])
                self.assertEqual(provider.call_count,cap)
                backup.assert_called_once_with(fmt,packet)
                validate.assert_called_once()

    def test_gemini_disabled_replays_real_local_editorial_contracts(self):
        from fatovia import reel_adaptive_author as reel,carousel_author as carousel
        from test_reel_adaptive_author import AdaptiveAuthorTests
        from test_carousel_source import SourceTests,caption_refs
        r=AdaptiveAuthorTests();r.setUp()
        doc,raw_reel=r.operative_manuscript()
        raw_reel["caption_evidence"]=["D1","D2","S1"]
        c=SourceTests();c.setUp()
        source_context=c.context()
        raw_car=c.draft(source_context)
        caption_refs(raw_car,["D1"])
        def verify(fmt,body,packet):
            # Exercise canonical rules on fixed fixtures, not a claim of model authorship.
            if fmt=="reel":
                built=reel.dossier(body,{doc["id"]:doc},r.now,new_author=True)
                return {"draft":built,"publish_allowed":False}
            rows,rejects=carousel.generate({"items":[c.item]},"",
                    call=lambda *a,**k:{"drafts":[body],"rejected":[]},context_for=lambda _:source_context)
            if rejects or len(rows)!=1:raise ValueError(rejects)
            return rows[0]
        with TemporaryDirectory() as tmp:
            j=Journal(Path(tmp)/"checkpoint.sqlite")
            gemini=Mock(side_effect=AssertionError("Gemini must stay disabled"))
            for fmt,packet,body in (("reel",doc,raw_reel),("carousel",c.item,raw_car)):
                with self.subTest(fmt=fmt):
                    key=j.enqueue(fmt,packet,100,0,gemini_disabled=True)
                    backup=Mock(return_value=body)
                    self.assertEqual(j.tick(key,0,gemini=gemini,backup=backup,validate=verify,
                                     budget_ok=lambda _:True,source_still_exact=lambda p:p==packet),
                                     "pending_independent_review")
                    backup.assert_called_once()
                    self.assertFalse(json.loads(j.read(key)["output"])["publish_allowed"])
            gemini.assert_not_called()

    def test_expiration_changed_source_or_missing_free_proof_prevent_calls(self):
        with TemporaryDirectory() as tmp:
            j=Journal(Path(tmp)/"checkpoint.sqlite")
            n=Mock(side_effect=AssertionError("unexpected external call"))
            opt=dict(gemini=n,backup=n,validate=n,budget_ok=lambda _:True,source_still_exact=lambda _:True)
            key=j.enqueue("reel",{"source":1},10,0)
            self.assertEqual(j.tick(key,0,**{**opt,"budget_ok":lambda _:False}),"free_budget_unverified")
            self.assertEqual(j.tick(key,1,**{**opt,"source_still_exact":lambda _:False}),"source_changed")
            key=j.enqueue("reel",{"source":2},10,0)
            self.assertEqual(j.tick(key,10,**opt),"expired")
            n.assert_not_called()

    def test_unknown_response_is_not_retried_and_does_not_create_draft(self):
        with TemporaryDirectory() as tmp:
            j=Journal(Path(tmp)/"checkpoint.sqlite")
            n=Mock(side_effect=ProviderError("provider_transport_unknown"))
            args=dict(gemini=n,backup=n,validate=n,budget_ok=lambda _:True,source_still_exact=lambda _:True)
            key=j.enqueue("carousel",{"source":1},100,0)
            self.assertEqual(j.tick(key,0,**args),"provider_transport_unknown")
            self.assertEqual(j.tick(key,50,**args),"nothing_due")
            self.assertIsNone(j.read(key)["output"])
            n.assert_called_once()

    def test_cloudflare_requires_free_plan_proof_before_any_inference(self):
        client=Mock()
        args=dict(account="f"*32,token="fictional",prompt="pt-BR",packet={"source":"official"},
                  schema={"type":"object"},session=client)
        with self.assertRaisesRegex(ProviderError,"free_plan_unverified"):
            cloudflare_json(**args,free_verifier=lambda a,b:"workers_paid")
        client.post.assert_not_called()

    def test_structured_response_is_cleanly_parsed_and_bounded(self):
        response=requests.Response()
        response.status_code=200
        response._content_consumed=True
        response._content=b'{"success":true,"result":{"response":"{\\"draft\\": \\"private\\"}"}}'
        client=Mock();client.post.return_value=response
        result=cloudflare_json(account="0"*32,token="fictional",free_verifier=lambda *_:"workers_free_no_overage",
             prompt="pt-BR",packet={"source":"official"},schema={"type":"object"},session=client)
        self.assertEqual(result,{"draft":"private"})
        self.assertFalse(client.post.call_args.kwargs["allow_redirects"])

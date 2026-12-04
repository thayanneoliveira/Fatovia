import unittest
from unittest.mock import patch
from fatovia import reel_art
from fatovia.reel_alignment import assess,recover,AlignmentError
from fatovia.reel_captions import timed_captions
from fatovia.reel_numbers import tokens, quantities

def words(text):
    return [{"text":w,"start":i*.5,"end":i*.5+.4} for i,w in enumerate(text.split())]

class LocalMediaRecoveryTests(unittest.TestCase):
    def test_document_fusion_preserves_editorial_words_and_time(self):
        script="O PL 6095 de 2026 foi apresentado.\nInclui quem tem menos de quatorze anos."
        observed=words("O PL6095 de 2026 foi apresentado. Inclui quem tem menos de 14 anos.")
        self.assertEqual(assess(script,2,observed,8)["reason"],"accepted")
        captions,_=timed_captions(script,2,observed,8)
        c=next(c for c in captions if c["text"]=="PL 6095")
        self.assertEqual((c["start"],c["end"]),(observed[1]["start"],observed[1]["end"]))
        self.assertEqual((c["reference_start"],c["reference_end"]),(1,2))
        self.assertEqual(c["timing"],"observed")

    def test_document_fusion_cannot_hide_age_or_identifier_error(self):
        script="O PL 6095/2026 inclui quem tem menos de quatorze anos."
        for observed in (
            "O PL6094/2026 inclui quem tem menos de 14 anos.",
            "O PL6095/2025 inclui quem tem menos de 14 anos.",
            "O PEC6095/2026 inclui quem tem menos de 14 anos.",
            "O PL6095/2026 inclui quem tem menos de 15 anos.",
            "O PL6095/2026 inclui quem tem menos de 14,5 anos.",
        ):
            with self.subTest(observed=observed):
                self.assertEqual(assess(script,1,words(observed),8)["reason"],"numeric disagreement")

    def test_non_document_numbers_and_sentence_boundaries_remain_distinct(self):
        self.assertEqual(quantities(tokens(["covid19","14","anos"])),[("N:14","")])
        self.assertNotEqual(tokens(["PL.","6095"]),tokens(["PL","6095"]))
        self.assertNotEqual(quantities(tokens(["PL06095"])),quantities(tokens(["PL6095"])))

    def test_safe_visual_intents_derive_from_bound_description(self):
        self.assertEqual(reel_art.intent_kind("intent:video_call"),"video_call")
        self.assertEqual(reel_art.intent_kind("Celular sobre a mesa com chamada de vídeo | unidade 1 do bloco 2"),"video_call")
        self.assertEqual(reel_art.intent_kind("Quadro compara presença no local e por vídeo"),"presence_comparison")
        self.assertEqual(reel_art.intent_kind("Tela com ícone de proteção da privacidade"),"privacy")
        for incompatible in ("intent:stock_url", "escudo genérico","sem mostrar chamada de vídeo",None):
            self.assertIsNone(reel_art.intent_kind(incompatible))

    def test_visual_dispatch_does_not_replace_the_queued_exact_art(self):
        plan={"id":"reel:editorial-camara-2662086","version":"99248c19e9e57e","scene_intents":["intent:video_call"]}
        with patch("fatovia.reel_presence_art.scene",return_value="approved existing art") as old, patch.object(reel_art,"intent_scene",return_value="new procedural art") as new:
            self.assertEqual(reel_art.scene(plan,0,.8),"approved existing art")
            new.assert_not_called()
            self.assertEqual(reel_art.scene({**plan,"version":"another"},0,.8),"new procedural art")
            new.assert_called_once_with("video_call",.8)
            old.assert_called_once_with(plan,0,.8)

    def test_numeric_failure_returns_bounded_diagnostic_without_tts(self):
        reports=[];calls=[]
        script="A regra inclui quem tem menos de quatorze anos."
        def transcribe(**kwargs):
            calls.append(kwargs)
            return words("A regra inclui quem tem menos de 15 anos.")
        with self.assertRaises(AlignmentError) as err:
            recover(script,1,8,transcribe,reports.append)
        self.assertEqual(len(calls),2)
        self.assertEqual(reports[0]["diagnostic"]["next_action"],"retry_local_asr_same_audio")
        d=err.exception.diagnostic
        self.assertEqual(d,reports[-1]["diagnostic"])
        self.assertEqual(d["reason_code"],"numeric_disagreement")
        self.assertEqual(d["next_action"],"compare_script_and_audio")
        self.assertFalse(d["publication_authorized"])
        self.assertEqual(d["external_calls"],0)

    def test_explicit_visual_intent_without_implementation_never_falls_back(self):
        plan={"id":"reel:editorial-camara-1","scene_intents":["intent:unimplemented"]}
        with patch.object(reel_art,"scene_index") as generic:
            with self.assertRaises(reel_art.VisualIntentError) as err:
                reel_art.scene(plan,0,.3)
            generic.assert_not_called()
        self.assertEqual(err.exception.diagnostic["next_action"],"revise_intent_and_review_new_plan")
        self.assertFalse(err.exception.diagnostic["publication_authorized"])

    def test_private_render_failure_artifact_does_not_authorize_publication(self):
        from pathlib import Path
        from fatovia import reel_render
        plan={"id":"reel:editorial-camara-1","version":"test","script_sha256":"script-hash"}
        err=reel_art.VisualIntentError(1,"explicit_intent_unsupported","revise_intent_and_review_new_plan")
        with patch.object(reel_render,"save") as save:
            reel_render.record_media_failure("reel-draft",plan,"audio-hash",err.diagnostic)
        path,event=save.call_args.args
        self.assertEqual(path,Path("reel-draft/media_recovery.json"))
        self.assertEqual(event["id"],plan["id"])
        self.assertEqual(event["version"],plan["version"])
        self.assertEqual(event["audio_sha256"],"audio-hash")
        self.assertEqual(event["script_sha256"],"script-hash")
        self.assertEqual(event["diagnostic"],err.diagnostic)
        self.assertFalse(event["publish_allowed"])

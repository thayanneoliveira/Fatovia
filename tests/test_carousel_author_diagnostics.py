import contextlib
import io
import json
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

from fatovia import carousel_author as author
from fatovia.carousel_guided import REVISION, sha, source
from fatovia.engine import from_camara


class CarouselAuthorDiagnosticsTests(unittest.TestCase):
    now = datetime.fromisoformat("2026-12-08T09:00:00-03:00")

    def item(self, number, **changes):
        row = from_camara(
            {"id": number, "siglaTipo": "PL", "numero": number, "ano": 2026,
             "ementa": "Dispõe sobre programas de educação e infraestrutura em escolas públicas para uso na rede municipal."},
            {"descricaoTramitacao": "Apresentação de Proposição", "dataHora": "2026-12-08"})
        row["topics"] = ["educacao"]
        row.update(changes)
        return row

    def test_daily_reservation_is_a_global_stop_not_a_source_failure(self):
        p = self.item(1)
        checked = Mock(side_effect=AssertionError("must not contact official source"))
        report = {}
        self.assertIsNone(author.reserve(
            {"pending": [p]}, self.now, "run", [{"day": "2026-12-08"}], [], [],
            live=checked, diagnostics=report))
        self.assertEqual(report, {"day": "2026-12-08", "prior_reservation_count": 1,
                                  "candidates": [], "status": "daily_reservation_exists"})
        checked.assert_not_called()

    def test_first_exclusion_reason_has_exact_version_and_real_live_result_only(self):
        capped = self.item(1, stage_date="2000-01-01")
        published = self.item(2, stage_date="2000-01-01")
        stale = self.item(3, stage_date=(self.now.date() - timedelta(days=15)).isoformat())
        held = self.item(4)
        guided = self.item(5, template_revision=REVISION)
        invalid = self.item(6, source_url="untrusted://credential-value")
        reference = self.item(7, summary="Susta os efeitos da Portaria nº 214, de 12 de novembro de 2026, do Instituto Brasileiro do Meio Ambiente.")
        missing_live = self.item(8)
        waiting = self.item(9)
        status = {"pending": [capped,published,stale,held,guided,invalid,reference,missing_live,waiting],
                  "published": [published], "publishing": held}
        row = {"day":"2026-12-07","documents":[source(capped)]}
        drafts = [{"source_sha256":sha(source(waiting))}]
        report = {}
        checked = Mock(return_value=False)
        with patch.object(author,"assessment",return_value="pending_independent_semantic_review"):
            self.assertIsNone(author.reserve(status,self.now,"run",[row,row],drafts,[],
                                             live=checked,diagnostics=report))
        self.assertEqual(report["status"],"no_eligible_source")
        by_id = {c["id"]:c for c in report["candidates"]}
        for p, code in [(capped,"source_attempt_limit"),(published,"already_published"),
                        (stale,"stale_or_future_stage"),(held,"publication_in_progress_or_held"),
                        (guided,"already_guided_queue"),(invalid,"invalid_candidate"),
                        (reference,"reference_only_summary"),(missing_live,"live_source_not_verified"),
                        (waiting,"existing_draft_awaiting_review")]:
            self.assertEqual(by_id[p["id"]],{"id":p["id"],"version":p["version"],
                             "code":code,"live_checked":p is missing_live})
        checked.assert_called_once_with(missing_live)
        self.assertNotIn("credential-value",json.dumps(report))

    def test_capacity_marks_remaining_source_unchecked_without_extra_request(self):
        candidates = [self.item(i) for i in range(1,6)]
        report = {}
        checked = Mock(return_value=True)
        job = author.reserve({"pending":candidates},self.now,"run",[],[],[],
                             live=checked,diagnostics=report)
        self.assertEqual(job["items"],candidates[:4])
        self.assertEqual(job["max_calls"],1)
        self.assertFalse(job["publish_allowed"])
        self.assertNotIn("candidates",job)
        self.assertEqual(checked.call_count,4)
        self.assertEqual(report["candidates"][-1],{"id":candidates[-1]["id"],
                         "version":candidates[-1]["version"],"code":"not_evaluated_capacity",
                         "live_checked":False})

    @patch("fatovia.politizei.exclusive",new=lambda:False)
    def test_reserve_cli_logs_global_stop_without_writes_or_private_values(self):
        output = io.StringIO()
        with patch("sys.argv",["carousel_author","reserve"]), \
             patch.dict("os.environ",{"GITHUB_RUN_ID":"42","GITHUB_RUN_ATTEMPT":"1",
                                      "FATOVIA_GEMINI_API_KEY":"sensitive-example-key"}), \
             patch.object(author,"now_local",return_value=self.now), \
             patch.object(author,"enabled",return_value=True), \
             patch.object(author,"permitted",return_value=True), \
             patch.object(Path,"is_file",return_value=True), \
             patch.object(author,"read",return_value=[]), \
             patch.object(author,"load",side_effect=lambda p: {"jobs":[{"day":"2026-12-08"}]} if p==author.JOBS else {}), \
             patch.object(author,"save") as save,contextlib.redirect_stdout(output):
            author.main()
        row = json.loads(output.getvalue())
        self.assertEqual(row["diagnostic"],"carousel-author-selection-v1")
        self.assertEqual(row["stage"],"reserve")
        self.assertEqual(row["status"],"daily_reservation_exists")
        self.assertFalse(row["publish_allowed"])
        self.assertNotIn("sensitive-example-key",output.getvalue())
        save.assert_not_called()

    @patch("fatovia.politizei.exclusive",new=lambda:False)
    def test_failed_produce_preserves_only_bounded_provider_diagnostics(self):
        from fatovia.carousel_provider import AuthorResponseError
        cases = [
            *[(AuthorResponseError("author_http_error", http_status=status),
               {"code":"author_http_error", "http_status":status}) for status in (400,429,503)],
            (AuthorResponseError("incomplete_author_response",finish_reason="MAX_TOKENS"),
             {"code":"incomplete_author_response","finish_reason":"MAX_TOKENS"}),
            (AuthorResponseError("manuscript_json_invalid"),{"code":"manuscript_json_invalid"}),
            (AuthorResponseError("example-secret"),{"code":"unknown_author_response"}),
            (AuthorResponseError("incomplete_author_response",finish_reason="example-secret"),
             {"code":"incomplete_author_response","finish_reason":"UNKNOWN"}),
            (RuntimeError("example-secret"),None),
        ]
        for exc,expected in cases:
            with self.subTest(exc=type(exc).__name__,expected=expected):
                output=io.StringIO()
                job={"day":"2026-12-08","run_id":"run","status":"reserved"}
                with patch("sys.argv",["carousel_author","produce"]), \
                     patch.dict("os.environ",{"GITHUB_RUN_ID":"run","GITHUB_RUN_ATTEMPT":"1","FATOVIA_GEMINI_API_KEY":"example-secret"},clear=True), \
                     patch.object(author,"now_local",return_value=self.now), \
                     patch.object(author,"enabled",return_value=True), \
                     patch.object(author,"permitted",return_value=True), \
                     patch.object(Path,"is_file",return_value=True), \
                     patch.object(author,"read",return_value=[]), \
                     patch.object(author,"load",side_effect=lambda p: {"jobs":[job]} if p==author.JOBS else {}), \
                     patch.object(author,"generate",side_effect=exc) as generate, \
                     patch.object(author,"save") as save,contextlib.redirect_stdout(output):
                    author.main()
                generate.assert_called_once()
                save.assert_called_once_with(author.JOBS,{"jobs":[job]})
                self.assertEqual(job["status"],"failed")
                row=json.loads(output.getvalue())
                self.assertEqual(row["draft_count"],0)
                self.assertFalse(row["publish_allowed"])
                self.assertEqual(job.get("response_diagnostic"),expected)
                self.assertEqual(row.get("response_diagnostic"),expected)
                self.assertNotIn("example-secret",output.getvalue()+json.dumps(job))

    def test_extra_trial_is_bound_to_exact_previous_attempt_and_deadline(self):
        now=datetime.fromisoformat("2026-12-10T13:00:00-03:00")
        old={"day":"2026-12-10","run_id":"48510055071","status":"completed","draft_count":0,
             "rejected":[{"id":"camara:2662601","reason":"annual_need_is_not_nominal_contract_term"}]}
        recovery={"day":"2026-12-10","previous_run_id":"48510055071","mode":"owner_one_off_after_correction"}
        item=self.item(7)
        item["stage_date"]="2026-12-10"
        with patch.object(author,"sufficient_for_author",return_value=True),patch.object(author,"validate_candidate",return_value=None),patch.object(author,"fresh_stage",return_value=True):
            def reserve(at, jobs, permit=recovery):
                return author.reserve({"pending":[item]},at,"extra",jobs,[],[],live=lambda _:True,recovery=permit)
            fresh=reserve(now,[old])
            self.assertEqual(fresh["recovery_of"],old["run_id"])
            self.assertEqual(fresh["max_calls"],1)
            self.assertFalse(fresh["publish_allowed"])
            self.assertIsNone(reserve(now.replace(minute=40),[old]))
            self.assertIsNone(reserve(now,[{**old,"run_id":"other"}]))
            self.assertIsNone(reserve(now,[old,fresh]))
            self.assertIsNone(reserve(now,[old],{**recovery,"mode":"not_scoped"}))

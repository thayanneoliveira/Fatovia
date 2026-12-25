import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
import requests
from fatovia.cohorts import collect, extract, learning_report, reviewed_duration


NOW=datetime(2026,12,26,16,tzinfo=timezone.utc)
H="a"*64
REEL="18187346119433133"
CAROUSEL="18187346119433134"
OTHER="18187346119433135"
LATE="18187346119433136"


def owned_post():
    return {"media_id":REEL, "format":"reel", "id":"reel:politizei-2026-12-25-tarifa-zero",
            "version":"abc12345", "evidence_sha256":H}


def response(name, value):
    return {"data":[{"name":name,"period":"lifetime","values":[{"value":value}]}]}


def media(mid, kind, age, permalink=None):
    row={"id":mid,"media_type":kind,"timestamp":(NOW-timedelta(hours=age)).isoformat()}
    if permalink: row["permalink"]=permalink
    return row


class ReelCohortTests(unittest.TestCase):
    def test_optional_metrics_do_not_restrict_base_or_query_carousel(self):
        calls=[]
        old={"media_id":"18187346119433111","target_hours":72,
             "observed_at":"2026-12-24T12:00:00+00:00","media_type":"CAROUSEL_ALBUM",
             "reach":2,"saved":0,"shares":1}
        state={"metric_cohorts":[old.copy()],"published":[owned_post()]}
        def client(path, params):
            calls.append((path,params.copy()))
            if path=="me":return {"user_id":"123456","username":"fato.via"}
            if path.endswith("/media"):
                return {"data":[media(REEL,"VIDEO",25),media(CAROUSEL,"CAROUSEL_ALBUM",25),
                                media(OTHER,"VIDEO",73,"https://www.instagram.com/reel/AB_1/"),
                                media(LATE,"VIDEO",80)]}
            mid=path.split("/")[0]
            name=params["metric"]
            if name=="ig_reels_avg_watch_time":
                if mid==OTHER: return response(name,0)
                # A real measured value is distinct from zero/unavailable.
                return response(name,12345)
            if name=="reels_skip_rate":
                if mid==OTHER: return response(name,32.75)
                raise requests.RequestException("permission not available")
            return response(name,{"reach":20,"views":24,"saved":0,"shares":4}[name])
        with patch.dict("os.environ",{"META_IG_USER_ID":"123456"}),patch("fatovia.cohorts.reviewed_duration",return_value=62.5):
            out=collect(state,NOW,client)
            self.assertEqual(out["new_reel_samples"],2)
            before=list(calls)
            self.assertEqual(collect(state,NOW,client)["new_reel_samples"],0)
            # Already-observed cohort triggers only the existing account/list reads.
            self.assertEqual(len(calls)-len(before),2)
        rows={x["media_id"]:x for x in state["metric_cohorts"]}
        self.assertEqual(rows[old["media_id"]],old)
        self.assertEqual(rows[REEL]["ig_reels_avg_watch_time"],12345)
        self.assertIsNone(rows[REEL]["reels_skip_rate"])
        self.assertEqual(rows[REEL]["metric_support"]["reels_skip_rate"],"unavailable")
        self.assertEqual(rows[OTHER]["ig_reels_avg_watch_time"],0)
        self.assertEqual(rows[OTHER]["reels_skip_rate"],32.75)
        self.assertIsNone(rows[OTHER]["follows"])
        self.assertEqual(rows[REEL]["duration_seconds"],62.5)
        self.assertEqual(rows[REEL]["editorial_version"],"abc12345")
        self.assertEqual(rows[REEL]["shares_per_reach"],.2)
        self.assertEqual(rows[REEL]["saved_per_reach"],0)
        self.assertNotIn("ig_reels_avg_watch_time",rows[CAROUSEL])
        self.assertNotIn(LATE,rows)
        for path, params in calls:
            if path.startswith(CAROUSEL): self.assertNotIn(params["metric"],("ig_reels_avg_watch_time","reels_skip_rate","follows"))
            if path.endswith("/insights"): self.assertNotEqual(params["metric"],"follows")
        breakdown=learning_report(state)["cohort_breakdown"]
        self.assertEqual(breakdown["24h_reel"]["reels_skip_rate"],{"n":0,"median":None})
        self.assertEqual(breakdown["72h_reel"]["reels_skip_rate"],{"n":1,"median":32.75})
        self.assertEqual(breakdown["72h_reel"]["ig_reels_avg_watch_time"],{"n":1,"median":0})

    def test_exact_duration_reused_only_for_published_review_version(self):
        ready={"version":"abc12345","manifest_sha256":H}
        review={"manifest_sha256":H,"decision":"approved","technical":{"video_seconds":62.5}}
        def read(path,*args,**kwargs):
            return json.dumps(ready if "muse_ready" in str(path) else review)
        with patch.object(Path,"read_text",read):
            self.assertEqual(reviewed_duration(owned_post()),62.5)
            self.assertIsNone(reviewed_duration(dict(owned_post(),version="old")))
            self.assertIsNone(reviewed_duration(dict(owned_post(),evidence_sha256="b"*64)))
            review["decision"]="rejected"
            self.assertIsNone(reviewed_duration(owned_post()))
        self.assertIsNone(reviewed_duration({}))

    def test_missing_invalid_and_fractional_values(self):
        self.assertEqual(extract(response("reels_skip_rate",37.3),"reels_skip_rate"),37.3)
        self.assertEqual(extract(response("ig_reels_avg_watch_time",12.5),"ig_reels_avg_watch_time"),12.5)
        self.assertIsNone(extract(response("reels_skip_rate",100.5),"reels_skip_rate"))
        self.assertIsNone(extract(response("shares",0.5),"shares"))
        self.assertIsNone(extract(response("shares",True),"shares"))
        self.assertIsNone(extract(response("shares",float("nan")),"shares"))
        self.assertIsNone(extract({"data":None},"shares"))
        self.assertIsNone(extract({"data":[{"name":"shares","total_value":None}]},"shares"))
        self.assertEqual(extract({"data":[{"name":"shares","total_value":{"value":0}}]},"shares"),0)

    def test_legacy_sample_and_no_denominator_are_safe(self):
        state={"metric_cohorts":[{"media_id":"old","target_hours":24,"media_type":"VIDEO","reach":0,"shares":0,"saved":0}]}
        self.assertEqual(learning_report(state)["cohort_breakdown"]["24h_reel"]["shares_per_reach"],{"n":0,"median":None})
        self.assertEqual(learning_report(state)["cohort_breakdown"]["24h_reel"]["views"],{"n":0,"median":None})

import unittest
from datetime import datetime, timedelta

from fatovia.muse_distribution import strategy

NOW = datetime.fromisoformat("2026-12-22T15:30:00-03:00")


def with_cohorts():
    state = {"published": [], "metric_cohorts": []}
    for fmt, media_type in (("reel", "VIDEO"), ("carousel", "CAROUSEL_ALBUM")):
        for index in range(13):
            mid = f"{fmt}-{index}"
            slot = 15 if index < 5 else 9
            stamp = NOW.replace(hour=slot) - timedelta(days=index+3)
            saves = 12 if fmt == "carousel" and slot == 15 else 3
            state["published"].append({"media_id": mid, "format": fmt, "published_at": stamp.isoformat()})
            state["metric_cohorts"].append({
                "media_id": mid, "media_type": media_type, "target_hours": 24,
                "published_at": stamp.isoformat(), "observed_at": (stamp + timedelta(hours=24)).isoformat(),
                "reach": 100, "saved": saves, "shares": 0,
            })
    return state


class MuseDistributionTests(unittest.TestCase):
    def test_deterministic_with_insufficient_samples(self):
        state = with_cohorts()
        state["metric_cohorts"] = state["metric_cohorts"][:-1]
        out = strategy(state, NOW, {"reel", "carousel"})
        self.assertEqual(out["reason"], "insufficient_comparable_cohorts")
        self.assertNotIn("preferred_format", out)
        self.assertFalse(out["quota_changed"])

    def test_unique_material_uplift_changes_only_priority(self):
        state = with_cohorts()
        out = strategy(state, NOW, {"reel", "carousel"})
        self.assertEqual(out["preferred_format"], "carousel")
        self.assertEqual(out["basis"], "meta_comparable_cohorts")
        self.assertEqual(out["estimated_lifts"]["carousel"]["absolute_gain"], .09)
        self.assertFalse(out["quota_changed"])
        self.assertEqual(strategy(state, NOW, {"reel"})["reason"], "no_competing_formats")

    def test_excludes_unmatched_wrong_age_and_duplicate_samples(self):
        state = with_cohorts()
        first = state["metric_cohorts"][0]
        first["observed_at"] = (datetime.fromisoformat(first["published_at"]) + timedelta(hours=36)).isoformat()
        state["metric_cohorts"] += [state["metric_cohorts"][1].copy() for _ in range(5)]
        state["metric_cohorts"].append({**state["metric_cohorts"][1], "media_id": "unmatched"})
        out = strategy(state, NOW, {"reel", "carousel"})
        self.assertEqual(out["estimated_lifts"]["reel"]["bucket_samples"], 4)
        self.assertNotIn("preferred_format", out)

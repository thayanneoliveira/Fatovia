from copy import deepcopy
from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch

from fatovia.carousel_guided import REVISION, sha, source
from fatovia.carousel_replenishment import ARCHIVE, eligible_discoveries, retire_exhausted

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)


def doc(number, version="v1", **kw):
    return {"id": f"camara:{number}", "version": version, "summary": "same official summary", **kw}


def exhausted(*pautas):
    return [{"documents": [source(x) for x in pautas]} for _ in range(2)]


class CarouselReplenishmentTests(TestCase):
    def test_seven_spent_and_one_hold_free_slots_without_reopening_them(self):
        spent = [doc(n) for n in range(7)]
        held = doc(7)
        state = {"pending": spent + [held], "reel_pending": [{"id":"reel:preserve"}],
                 "publication_holds": [{"transaction": deepcopy(held), "resolution": None}]}
        pristine = deepcopy(state)
        jobs = exhausted(*spent)
        history = deepcopy(jobs)
        self.assertEqual(len(retire_exhausted(state, jobs, [], [], NOW)), 7)
        self.assertEqual(state["pending"], [held])
        self.assertEqual(state["publication_holds"], pristine["publication_holds"])
        self.assertEqual(state["reel_pending"], pristine["reel_pending"])
        self.assertEqual(jobs, history)
        self.assertEqual([x["item"] for x in state[ARCHIVE]], spent)
        updated = doc(0, "v2")
        fresh = doc(8)
        kept, reasons = eligible_discoveries(spent + [held, doc(7,"v2"), updated, fresh], state, jobs)
        self.assertEqual(kept, [updated, fresh])
        self.assertEqual([x["reason"] for x in reasons], ["source_attempt_limit"] * 7 + ["publication_lock"] * 2)
        self.assertEqual(retire_exhausted(state, jobs, [], [], NOW), [])
        self.assertEqual(len(state[ARCHIVE]), 7)

    def test_keeps_ready_guided_reviewable_media_and_transaction(self):
        guided = doc(1, template_revision=REVISION)
        pending_review = doc(2)
        approved = doc(3)
        invalid = doc(4)
        rejected = doc(5)
        source_in_flight = doc(6)
        state = {"pending":[guided,pending_review,approved,invalid,rejected,source_in_flight],
                 "publishing":{"id":source_in_flight["id"],"version":source_in_flight["version"]}}
        jobs = exhausted(*state["pending"])
        statuses = ("pending_independent_semantic_review","semantic_approved","invalid_independent_review","semantic_rejected")
        drafts = [{**item,"source_sha256":sha(source(item)),"status":status}
                  for item,status in zip([pending_review,approved,invalid,rejected],statuses)]
        with patch("fatovia.carousel_replenishment.assessment", side_effect=lambda a,b,c,d:b["status"]):
            self.assertEqual(retire_exhausted(state,jobs,drafts,[],NOW),[
                {"id":rejected["id"],"version":rejected["version"],"reason":"source_attempt_limit"}])
        self.assertEqual(state["pending"], [guided,pending_review,approved,invalid,source_in_flight])

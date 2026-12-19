import unittest
from fatovia.author_schema import bind_offered_sources, carousel_schema, reel_schema


class BoundAuthorTest(unittest.TestCase):
    offered = {("camara:12", "abc"): ["D1", "E1"], ("civic:energia", "def"): ["E1", "C1"]}

    def test_carousel_scopes_provider_fields_to_batch(self):
        fields = bind_offered_sources(carousel_schema(), self.offered, carousel=True)["properties"]
        draft = fields["drafts"]["items"]["properties"]
        self.assertEqual(draft["version"]["enum"], ["abc", "def"])
        self.assertEqual(draft["id"]["enum"], ["camara:12", "civic:energia"])
        self.assertEqual(draft["id"], fields["rejected"]["items"]["properties"]["id"])
        self.assertEqual(draft["cards"]["items"]["properties"]["evidence_ids"]["items"]["enum"], ["C1", "D1", "E1"])

    def test_reel_scopes_caption_without_mutating_future_requests(self):
        fields = bind_offered_sources(reel_schema(True), self.offered, carousel=False)["properties"]
        draft = fields["manuscripts"]["items"]["properties"]
        self.assertEqual(draft["caption_evidence"]["items"]["enum"], ["C1", "D1", "E1"])
        self.assertEqual(draft["source_id"], fields["rejected"]["items"]["properties"]["source_id"])
        self.assertNotIn("enum", reel_schema(True)["properties"]["manuscripts"]["items"]["properties"]["source_id"])

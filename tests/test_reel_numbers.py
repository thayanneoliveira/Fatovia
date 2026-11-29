import unittest
from fatovia.reel_alignment import assess,MIN_MATCH
from fatovia.reel_numbers import tokens,quantities
def words(s):
    return [{"text":w,"start":i*.5,"end":i*.5+.4} for i,w in enumerate(s.split())]
class NumericTests(unittest.TestCase):
    def test_exact_cardinal_and_percent(self):
        s="Em dois mil e vinte e cinco, o Brasil exportou quase quinze milhões de dólares.\nA China tinha noventa e quatro por cento em dois mil e vinte e quatro."
        w="Em 2025, o Brasil exportou quase 15 milhões de dólares. A China tinha 94% em 2024."
        result=assess(s,2,words(w),15)
        self.assertEqual(result["reason"],"accepted")
        self.assertEqual(result["ratio"],1)
        self.assertLess(result["raw_ratio"],MIN_MATCH)
        self.assertEqual(result["starts"],[0,5.0])
    def test_wrong_number_never_passes(self):
        s=" ".join(["palavra"]*100)+" noventa e quatro por cento"
        for wrong in ("49%","94","94,5%"):
            self.assertEqual(assess(s,1,words(" ".join(["palavra"]*100)+" "+wrong),60)["reason"],"numeric disagreement")
    def test_scale_not_erased(self):
        self.assertNotEqual(quantities(tokens("quinze milhões".split())),quantities(tokens("15 bilhões".split())))
        self.assertEqual(quantities(tokens("quinze milhões".split())),quantities(tokens("15 milhões".split())))
    def test_punctuation_and_article(self):
        self.assertEqual(tokens(["uma","proposta"])[0][0],"uma")
        self.assertEqual(tokens(["94","%"])[0][0],"N:94%")
        self.assertNotEqual(tokens(["1,5"])[0][0],tokens(["15"])[0][0])
        self.assertNotEqual(tokens(["vinte.","e","cinco"])[0][0],"N:25")
    def test_no_fuzzy_replacement(self):
        s="O projeto ainda está em discussão e não é lei."
        result=assess(s,1,words("O projeto ainda está em discussão e já é lei."),8)
        self.assertNotEqual(result["reason"],"accepted")

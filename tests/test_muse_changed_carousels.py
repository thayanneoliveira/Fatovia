import unittest
from copy import deepcopy
from fatovia.muse_changed_carousels import unchanged_carousels

class UnchangedCarousels(unittest.TestCase):
    def test_reel_change_does_not_recreate_carousel(self):
        old = dict(date='2026-12-22',context='x',pieces=[dict(format='reel',script='old'),dict(format='carousel',origin='old',cards=['text'])])
        new = deepcopy(old)
        new['source_sha256'] = 'new'
        new['pieces'][0].update(script='new',origin='new')
        self.assertTrue(unchanged_carousels(old,new))
        new['pieces'][1]['cards']=['changed']
        self.assertFalse(unchanged_carousels(old,new))
    def test_new_edition_is_never_skipped(self):
        self.assertFalse(unchanged_carousels(dict(date='old',pieces=[]),dict(date='new',pieces=[])))

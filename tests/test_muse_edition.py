from datetime import date
from pathlib import Path
import unittest
from fatovia.muse_edition import parse

class MuseBridge(unittest.TestCase):
    day=date(2026,12,19)
    source=Path('intake/politizei/2026-12-19.md').read_bytes()

    def test_full_edition(self):
        result=parse(self.source,self.day)
        self.assertFalse(result['publish_allowed'])
        self.assertEqual([len(p.get('cards',[])) for p in result['pieces']],[0,7,7,7,7])
        for piece in result['pieces']:
            self.assertFalse(piece['problems'])
            self.assertGreater(len(piece['caption']),2200)
            self.assertIn(piece['caption'].encode(),self.source)
            self.assertEqual(piece['delivery_note'],'caption_over_2200')
            self.assertFalse(piece['publish_allowed'])

    def test_isolation(self):
        rows=parse(self.source.replace(b'**Card 2**',b'',1),self.day)['pieces']
        self.assertEqual([i for i,x in enumerate(rows) if x['problems']],[1])
        with self.assertRaises(ValueError):parse(self.source,date(2026,12,20))

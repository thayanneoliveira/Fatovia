import unittest
from datetime import datetime,timedelta
from unittest.mock import patch
from fatovia import politizei as desk
from fatovia import carousel_author


class DeskTests(unittest.TestCase):
    now=datetime.fromisoformat("2026-12-19T23:59:00-03:00")

    def test_binding(self):
        for fmt in ("carousel","reel"):
            row=desk.bind({"author":"Muse","publish_allowed":False,"manuscript_origin":"politizei","title":"teste"},fmt,self.now.date(),b"export")
            self.assertTrue(desk.current(row,fmt,self.now))
            self.assertFalse(desk.current(row,fmt,self.now+timedelta(minutes=1)))
            self.assertFalse(desk.current({**row,"title":"troca"},fmt,self.now))
            self.assertFalse(desk.current(row,"carousel" if fmt=="reel" else "reel",self.now))
            self.assertFalse(desk.current({},fmt,self.now))

    def test_stale_and_unbound(self):
        for fmt in ("carousel","reel"):
            self.assertFalse(desk.accepts({"format":fmt,"id":"old"},self.now))

    def test_no_substitute(self):
        with patch.object(carousel_author,"generate") as generate,patch.object(carousel_author,"reserve") as reserve:
            for phase in ("reserve","produce"):
                with patch("sys.argv",["author",phase]):
                    carousel_author.main()
            generate.assert_not_called()
            reserve.assert_not_called()

    def test_reel_canonical(self):
        row=desk.bind({"author":"Muse","publish_allowed":False,"manuscript_origin":"politizei","id":"politizei-x"},"reel",self.now.date(),b"raw")
        item=dict(format="reel",id="reel:editorial-politizei-x",version="123",caption="legenda",script_sha256="abc")
        with patch("fatovia.reel_editorial.load_docket",return_value={"candidates":[row]}),patch("fatovia.reel_editorial.build",return_value=item):
            self.assertTrue(desk.accepts(item,self.now))
            self.assertFalse(desk.accepts({**item,"version":"124"},self.now))

    def test_no_diagram_over_face(self):
        from fatovia import reel_art as art
        from PIL import Image
        for seed in ("ab1abc","bcaabc","cdefab","f91cab"):
            plan={"seed":seed,"topic":"educacao"}
            shot=art.scene(plan,6,1)
            ref=art.v.A(Image.new("RGB",(1620,2880),art.PALETTES[int(seed[:3],16)%4][0]))
            art.human(ref,270,667,1.74,seed,1,1)
            crop=(475,650,605,764)
            expected=ref.im.resize((1080,1920),Image.Resampling.LANCZOS).crop(crop)
            self.assertEqual(shot.crop(crop).tobytes(),expected.tobytes())

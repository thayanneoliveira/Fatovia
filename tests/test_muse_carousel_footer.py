"""Regression: a long source label must never collide with the paging dots."""
import json
import subprocess
import sys
from pathlib import Path
import importlib.util
import tempfile
import os
import unittest

@unittest.skipUnless(importlib.util.find_spec('fitz') and importlib.util.find_spec('reportlab'), 'renderer dependencies')
class TestCarouselFooter(unittest.TestCase):
  def test_full_footer_reference_has_separate_region(self):
    import fitz
    tmp=tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    tmp_path=Path(tmp.name)
    root = Path(__file__).resolve().parents[1]
    label = ("Comissão Representativa do Congresso Nacional, recesso 2026/2027 "
             "(CF art. 58, §4º; Resolução nº 3/1990-CN)")
    rows = [{
        "name": "Carrossel - teste de rodapé", "format": "carousel",
        "slug": "footer-long", "section": "Carrossel", "reference": label,
        "problems": [], "cards": ["O que muda?\n\nUm exemplo didático."]*6 +
        ["Como cobrar?\n\nConfira a fonte. Salve para conferir o prazo. Compartilhe com quem precisa."]
    }]
    packet = {"publish_allowed": False, "source_sha256": "0"*64,
              "date": "2026-12-24", "pieces": rows}
    edition = tmp_path/"edition.json"
    edition.write_text(json.dumps(packet,ensure_ascii=False),encoding="utf-8")
    for mode in ("default", "fallback"):
      with self.subTest(mode=mode):
        out = tmp_path/mode
        env = dict(os.environ)
        if mode == "fallback": env["MUSE_FONT_ROOT"] = str(tmp_path/"missing-font-root")
        subprocess.run([sys.executable,str(root/"production/politizei/cards.py"),
                    str(edition),str(out)],cwd=root,env=env,check=True,timeout=60)
        assert json.loads((out/"report.json").read_text())[0]["status"]=="private_preview"
        with fitz.open(out/"footer-long/footer-long.pdf") as doc:
            assert len(doc)==7
            for page in doc:
                spans=[s for b in page.get_text("dict")["blocks"] if "lines" in b
                       for l in b["lines"] for s in l["spans"]
                       if s["bbox"][1]>1209 and s["text"]!="@fato.via"]
                assert 1<=len(spans)<=4
                assert " ".join(" ".join(s["text"] for s in spans).split())==label
                assert all(289<=s["bbox"][0] and s["bbox"][2]<=761 and
                           s["bbox"][1]>1209 and s["bbox"][3]<1330 for s in spans)

import json,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from fatovia import muse_document_checkpoint as c

class TestDocumentCheckpoint(unittest.TestCase):
    def test_exact_manifest_and_route_cache(self):
        url='https://www.gov.br/document';day='2026-12-27';m='a'*64
        doc=dict(url=url,retrieved_from=url,version='b'*64,text='official evidence '*25,context_anchors=[])
        with tempfile.TemporaryDirectory() as t,patch.object(c,'BASE',Path(t)):
            fetch=Mock(return_value=doc)
            self.assertEqual(c.get(url,day,m,fetch),doc)
            self.assertEqual(c.get(url,day,m,fetch),doc);fetch.assert_called_once_with(url)
            self.assertIsNone(c.read(Path(t),day,'c'*64,url))
            self.assertIsNone(c.read(Path(t),'2026-12-28',m,url))
            path=c.checkpoint_path(Path(t),day,m,url);bad=json.loads(path.read_text());bad['document']['text']+=' tampered';path.write_text(json.dumps(bad))
            self.assertIsNone(c.read(Path(t),day,m,url))
            c.write(Path(t),day,m,url,doc)
            with patch.object(c,'official_retrieval_url',return_value='https://legis.senado.gov.br/norma/1'):
                self.assertIsNone(c.read(Path(t),day,m,url))

if __name__=='__main__':unittest.main()

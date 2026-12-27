import copy,json,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import patch
from fatovia import muse_correction_evidence as c

class TestSourcePendingCorrection(unittest.TestCase):
    def test_only_exact_material_muse_rejection_with_failed_source_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            now=datetime.now(c.TZ); day=now.date().isoformat(); slug='topic'; manifest='a'*64; video='b'*64
            row=dict(day=day,slug=slug,format='reel',source='https://www.gov.br/example',additional=[]); proof=dict(manifest_sha256=manifest,run_id=5,media_sha256=[video])
            retry=dict(schema=1,day=day,slug=slug,manifest_sha256=manifest,failure_kind='source',limit='source_unavailable',attempt=1,publish_allowed=False,recorded_at=now.isoformat())
            critique=dict(schema=1,reviewer='Muse',scope='complete_mp4',decision='revise',manifest_sha256=manifest,video_sha256=video,checked_at=now.isoformat(),material_blockers=['Specific unsupported claim in exact movie'],observations='Real frames examined in the unchanged full video.')
            def write(kind,obj):
                p=Path(folder,'data',kind,day,slug+'.json');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj));return p
            rp=write('muse_audit_retries',retry);cp=write('muse_creative_reviews',critique)
            def check():return c.permits_correction(folder,row,manifest)
            with patch.object(c,'checked_record',return_value=proof):
                self.assertTrue(check())
                for field,value in [('manifest_sha256','c'*64),('decision','ready'),('video_sha256','d'*64),('scope','script'),('material_blockers',[])]:
                    write('muse_creative_reviews',dict(critique,**{field:value}));self.assertFalse(check(),field)
                write('muse_creative_reviews',critique)
                for field,value in [('failure_kind','provider'),('manifest_sha256','x'*64),('publish_allowed',True),('attempt',0)]:
                    write('muse_audit_retries',dict(retry,**{field:value}));self.assertFalse(check(),field)
                rp.unlink();self.assertFalse(check())
                write('muse_audit_retries',retry)
                self.assertFalse(c.permits_correction(folder,dict(row,format='carousel'),manifest))
                with patch.object(c,'checked_record',return_value=None):self.assertFalse(check())
                carousel=dict(row,format='carousel')
                document=dict(retry,failure_kind='document',limit='source_unverified',reason='source unavailable',source_url=row['source'],audit_run=99)
                write('muse_audit_retries',document)
                self.assertTrue(c.permits_correction(folder,carousel,manifest))
                for field,value in [('source_url','https://www.gov.br/wrong'),('audit_run',0),('reason','unknown'),('manifest_sha256','x'*64)]:
                    write('muse_audit_retries',dict(document,**{field:value}));self.assertFalse(c.permits_correction(folder,carousel,manifest),field)

if __name__=='__main__':unittest.main()

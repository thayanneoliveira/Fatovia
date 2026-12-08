import os
import tempfile
import unittest
from datetime import datetime,timedelta
from pathlib import Path
from fatovia.engine import from_camara
from fatovia.evidence import seal
from fatovia.render import render
from fatovia.editorial_audit import review,approved,POLICY

NOW=datetime.fromisoformat("2026-11-14T12:00:00-03:00")
class AuditTests(unittest.TestCase):
    def test_report_binds_bytes_and_persists(self):
        old=os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                item=from_camara({"id":12345,"siglaTipo":"PL","numero":12,"ano":2026,
                    "ementa":"Dispõe sobre transparência de indicadores de saúde e acesso a relatórios públicos."},
                    {"descricaoTramitacao":"Apresentação","dataHora":"2026-11-14"})
                render(item)
                seal(item,NOW)
                item["status"]="ready"
                row=review(item,NOW,source_check=lambda _:True)
                self.assertEqual(row["decision"],"approved_documentary_only")
                report={"policy":POLICY,"reviews":[row]}
                self.assertTrue(approved(item,NOW,report))
                self.assertTrue(approved(item,NOW+timedelta(hours=25),report))
                self.assertTrue(approved(item,NOW+timedelta(days=60),report))
                self.assertFalse(approved(item,NOW-timedelta(seconds=1),report))
                self.assertFalse(approved(item,NOW,{"policy":POLICY,"reviews":[]}))
                p=Path(item["cards"][0])
                p.write_bytes(p.read_bytes()+b"tamper")
                self.assertFalse(approved(item,NOW,report))
                self.assertEqual(review(item,NOW,source_check=lambda _:True)["decision"],"rejected")
                self.assertEqual(review(item,NOW,source_check=lambda _:False)["decision"],"rejected")
            finally:
                os.chdir(old)

    def test_host_check_reuses_exact_local_hashes_but_refetches_public_bytes(self):
        from unittest.mock import Mock, patch
        from fatovia import editorial_audit as audit
        from fatovia import carousel_guided as guided
        item={"id":"camara:12345","version":"a"*14,"template_revision":guided.REVISION,
              "guided_carousel":{"id":"draft"}}
        local=b"\xff\xd8\xffreviewed jpeg"
        hashes=[audit.sha(local)]*7
        matrix={"checked":True}
        row={"id":item["id"],"version":item["version"],"decision":"approved_documentary_only",
             "policy":POLICY,"checked_at":NOW.isoformat(),"issues":[],"content_sha256":"sealed",
             "semantic_status":"semantic_approved","visual_status":"visual_approved",
             "card_sha256":hashes,"claim_matrix":matrix,"claim_matrix_sha256":audit.digest(matrix)}
        report={"policy":POLICY,"reviews":[row]}
        response=Mock(status_code=200,headers={"content-type":"image/jpeg"})
        response.iter_content.side_effect=lambda _: iter([local])
        connection=Mock()
        connection.__enter__=Mock(return_value=response)
        connection.__exit__=Mock(return_value=False)
        session=Mock()
        session.get.return_value=connection
        with patch.object(audit,"load",return_value=report),patch.object(audit,"fingerprint",return_value="sealed"), \
             patch.object(audit,"build",return_value=matrix),patch.object(audit,"inspect_files",return_value=hashes) as files, \
             patch.object(guided,"assessment",return_value="semantic_approved"), \
             patch.object(guided,"media_assessment",return_value="visual_approved") as visual:
            self.assertTrue(audit.verify_hosted(item,NOW,session=session))
            files.assert_called_once_with(item)
            visual.assert_called_once_with(item,hashes,NOW)
            self.assertEqual(session.get.call_count,7)
            self.assertTrue(all(not c.kwargs["allow_redirects"] for c in session.get.call_args_list))
            response.iter_content.side_effect=lambda _: iter([b"changed served bytes"])
            session.get.reset_mock()
            files.reset_mock()
            self.assertFalse(audit.verify_hosted(item,NOW,session=session))
            session.get.assert_called_once()
            files.assert_called_once_with(item)
            visual.return_value="visual_rejected"
            session.get.reset_mock()
            self.assertFalse(audit.verify_hosted(item,NOW,session=session))
            session.get.assert_not_called()

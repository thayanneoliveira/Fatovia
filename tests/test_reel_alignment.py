import unittest
from fatovia.reel_alignment import assess,recover,AlignmentError,MIN_MATCH

SCRIPT="Uma proposta muda a regra.\nO efeito depende do texto."
def words(text):
    return [{"text":w,"start":i*.5,"end":i*.5+.4} for i,w in enumerate(text.split())]

class AlignmentRecoveryTests(unittest.TestCase):
    def test_first_pass_no_retry(self):
        calls=[]; reports=[]
        def transcribe(**options):
            calls.append(options);return words(SCRIPT)
        _,starts,ratio,name=recover(SCRIPT,2,6,transcribe,reports.append)
        self.assertEqual(name,"baseline")
        self.assertEqual(len(calls),1)
        self.assertEqual(ratio,1)
        self.assertEqual(starts,[0,2.5])
        self.assertEqual(reports[-1]["minimum_match"],MIN_MATCH)
    def test_second_pass_same_audio_recovery(self):
        calls=[]; reports=[]
        def transcribe(**options):
            calls.append(options)
            return words("palavras erradas") if len(calls)==1 else words(SCRIPT)
        _,_,ratio,name=recover(SCRIPT,2,6,transcribe,reports.append)
        self.assertEqual(len(calls),2)
        self.assertEqual(name,"independent_segments")
        self.assertGreaterEqual(ratio,.94)
        self.assertFalse(calls[1]["condition_on_previous_text"])
        self.assertEqual(len(reports[-1]["attempts"]),2)
        self.assertEqual(reports[-1]["attempts"][0]["reason"],"ASR disagreement")
    def test_failure_never_weakens_gate(self):
        calls=[]; reports=[]
        def transcribe(**options):
            calls.append(options);return words("Uma proposta muda a regra. O efeito depende.")
        with self.assertRaises(AlignmentError):recover(SCRIPT,2,6,transcribe,reports.append)
        self.assertEqual(len(calls),2)
        self.assertEqual(reports[-1]["status"],"rejected")
        self.assertTrue(all(a["ratio"]<.94 for a in reports[-1]["attempts"]))
    def test_timestamp_gate_and_plan_gate(self):
        bad=words(SCRIPT);bad[1]["start"]=-1
        self.assertEqual(assess(SCRIPT,2,bad,6)["reason"],"invalid_timestamps")
        self.assertEqual(assess(SCRIPT,3,words(SCRIPT),6)["reason"],"invalid_plan")
    def test_missing_shot_even_with_high_global_match(self):
        script=" ".join(["palavra"]*50)+"\nÚnica"
        self.assertEqual(assess(script,2,words(" ".join(["palavra"]*50)),26)["reason"],"missing aligned shot")

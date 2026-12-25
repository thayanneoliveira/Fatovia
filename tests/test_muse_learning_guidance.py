from unittest import TestCase
from fatovia.muse_learning_guidance import feedback

class EditorialFeedbackTests(TestCase):
    def test_prior_editions_preserve_existing_prompt(self):
        for fmt in ("reel", "carousel"):
            self.assertEqual(feedback("2026-12-25", fmt), "")
    def test_carousel_requires_context_not_template(self):
        guide=feedback("2026-12-26", "carousel")
        for text in ("qual card", "Não exija tutorial", "propostas", "melhoria desejável", "sem bloquear", "Não crie critério"):
            self.assertIn(text, guide)
    def test_reel_learning_is_not_gate(self):
        guide=feedback("2026-12-26", "reel")
        for text in ("consequência prática", "dilema/curiosidade", "outro caminho natural", "retenção medida", "sem criar um novo gate"):
            self.assertIn(text, guide)

import unittest
from fatovia.reel_captions import phrase_groups,timed_captions
from fatovia.reel_alignment import AlignmentError
def words(text):
    return [{"text":w,"start":i*.3,"end":i*.3+.24} for i,w in enumerate(text.split())]
class CaptionTests(unittest.TestCase):
    def test_rare_earths_orthography(self):
        s="O que seu celular tem a ver com uma disputa que envolve algumas das maiores economias do mundo? Ele pode conter terras raras. Esses elementos ajudam a fabricar ímãs usados em eletrônicos, motores elétricos e turbinas eólicas. E o Brasil possui uma das maiores reservas do planeta. Então por que ter o minério não basta? Imagine vender cacau e comprar de volta chocolate. Quem fica com o valor criado pela transformação? Com as terras raras, a lógica é parecida. Entre a mina e o ímã, existem várias etapas industriais complexas. Em dois mil e vinte e cinco, o Brasil exportou quase quinze milhões de dólares em concentrados de terras raras. No mesmo ano, importou mais de trinta milhões em produtos da transformação desses elementos. São categorias diferentes, mas ajudam a entender o desafio. A China, por sua vez, dominava a produção mundial de ímãs permanentes sinterizados, com noventa e quatro por cento em dois mil e vinte e quatro. Em setembro de dois mil e vinte e seis, o Brasil instituiu uma política nacional para minerais críticos e estratégicos. Exportar pode atrair investimentos e gerar receitas mais cedo. Industrializar pode agregar valor, mas exige capital, tecnologia, tempo e cuidado ambiental. Parcerias internacionais com processamento local e transferência de tecnologia também podem fazer parte do caminho. A questão não é só quanto minério temos. É quanto valor conseguimos gerar com ele. Que caminho você escolheria?"
        t=s.replace("seu celular","se o celular").replace("turbinas eólicas","turbinas eóricas").replace("ímãs","imas").replace("ímã,","iman,").replace("instituiu","institui").replace("dois mil e vinte e cinco","2025").replace("dois mil e vinte e quatro","2024").replace("dois mil e vinte e seis","2026").replace("quinze milhões","15 milhões").replace("trinta milhões","30 milhões").replace("noventa e quatro por cento","94 %").replace("2025, o Brasil","2025, Brasil")
        result,audit=timed_captions(s,1,words(t),90)
        text=" ".join(w["text"] for w in result)
        for good in ("seu celular","turbinas eólicas","ímã,","ímãs permanentes","Brasil instituiu","94%","2025, o Brasil"):
            self.assertIn(good,text)
        for bad in ("eóricas","iman,","imas permanentes","Brasil institui uma","se o celular"):
            self.assertNotIn(bad,text)
        self.assertEqual(audit["word_coverage"],1.0)
        self.assertTrue(audit["estimates"])
    def test_exact_punctuation_and_case(self):
        s="Olá! A política pública protege direitos.\nVocê conhece a proposta?"
        r,a=timed_captions(s,2,words(s.lower().replace("!","").replace("?","")),6)
        self.assertEqual(" ".join(w["text"] for w in r)," ".join(s.split()))
        self.assertEqual(a["estimates"],[])
    def test_blocks_critical_mismatch(self):
        s=" ".join(["palavra"]*50)+" não pode alterar a lei."
        with self.assertRaises(AlignmentError):
            timed_captions(s,1,words(s.replace("não","já")),30)
    def test_wrong_number_blocked(self):
        s=" ".join(["palavra"]*50)+" noventa e quatro por cento."
        with self.assertRaises(AlignmentError):timed_captions(s,1,words(s.replace("noventa e quatro por cento","49%")),30)
    def test_long_mismatch_blocked(self):
        s=" ".join(["palavra"]*100)+" quatro palavras que mudam."
        with self.assertRaises(AlignmentError):timed_captions(s,1,words(s.replace("palavras que mudam","outras coisas diferentes")),60)

    def test_phrase_display_preserves_all_words_and_respects_sentence_breaks(self):
        s="Quem tem de provar? A proposta põe essa obrigação no fornecedor."
        groups=phrase_groups(words(s))
        self.assertEqual(groups[0][0],["Quem","tem","de","provar?"])
        self.assertEqual(" ".join(w for group,_ in groups for w in group),s)
        self.assertTrue(all(len(" ".join(group))<=34 for group,_ in groups))

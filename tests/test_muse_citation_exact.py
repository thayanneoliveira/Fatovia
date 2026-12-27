import unittest
from fatovia.muse_review_validation import citation_errors
class CitationValidation(unittest.TestCase):
    def test_only_literal_seen(self):
        raw=[{'text':'An exact source quote here. A different omitted passage.'}]
        seen=[{'text':'An exact source quote here.'}]
        d={'citations':[{'claim':'claim','document':0,'quote':'An exact source quote here.'}]}
        self.assertEqual(citation_errors(d,raw,seen,1),[])
        for quote in ['A different omitted passage.','An invented quote.','source']:
            self.assertEqual(citation_errors({'citations':[dict(d['citations'][0],quote=quote)]},raw,seen,1),['citation_0_not_literal_in_supplied_document'])
        self.assertEqual(citation_errors(d,raw,seen,2),['missing_citations'])
if __name__=='__main__':unittest.main()

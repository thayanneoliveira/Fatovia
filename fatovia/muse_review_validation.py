"""Validate exact citations against both source and supplied review context."""
from .muse_sources import normalize

def citation_errors(verdict,docs,review_docs,min_count):
    citations=verdict.get('citations')
    if not isinstance(citations,list) or len(citations)<min_count:
        return ['missing_citations']
    errors=[]
    for i,c in enumerate(citations):
        try:
            document=c['document'];quote=c['quote']
            valid=(type(document) is int and 0<=document<len(docs) and bool(c['claim'])
                   and isinstance(quote,str) and len(quote)>=12
                   and normalize(quote) in normalize(docs[document]['text'])
                   and normalize(quote) in normalize(review_docs[document]['text']))
        except (TypeError,ValueError,KeyError,AttributeError,IndexError):
            valid=False
        if not valid:errors.append('citation_'+str(i)+'_not_literal_in_supplied_document')
    return errors

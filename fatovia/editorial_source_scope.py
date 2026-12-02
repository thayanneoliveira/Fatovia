"""Narrow preselection of self-contained official abstracts.
Source identity and freshness are not evidence of enough context for storytelling.
Only known reference-only shapes are deferred; independent review decides sufficiency.
"""
import re
def reference_only(item):
    if not str(item.get("id","")).startswith("camara:"):return False
    text=str(item.get("summary","")).strip()
    # A reference to another normative act, with no description of its content.
    return bool(re.fullmatch(r"(?:Susta|Revoga|Suspende)(?:\s+os\s+efeitos\s+d[aeo])?\s+(?:a\s+|o\s+)?(?:Portaria|Resolução|Decreto|Instrução Normativa)\s+n[º°o.]?\s*[\w./-]+,\s+de\s+[^,]+,\s+d[aeo]\s+[^.;]+\.?",text,re.I))
def sufficient_for_author(item):
    return not reference_only(item)

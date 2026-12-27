"""Normalize only documentary layout artifacts; preserve substantive text."""
import re
import unicodedata


def normalize_layout(text):
    compact = ' '.join(unicodedata.normalize('NFC', text).split())
    # HTML extraction can insert a space between an inline tag and its comma.
    # Never collapse spaces inside numerical decimals.
    return re.sub(r'(?<=\S) +,(?= |$)', ',', compact)

"""Conservative Portuguese numeric normalization with original word spans.

Only exact cardinal/percentage/document-ID equivalences are collapsed. No fuzzy number
matching, no rounding, no conflation of scale words or negation.
"""
import re,unicodedata
from decimal import Decimal

def plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))

def lex(s):
    return plain(s).strip(" \t\n.,;:!?()[]{}\"“”‘’")

UNITS=dict(zip("zero um dois tres quatro cinco seis sete oito nove dez onze doze treze catorze quinze dezesseis dezessete dezoito dezenove".split(),range(20)))
UNITS.update({"uma":1,"duas":2,"quatorze":14})
TENS=dict(zip("vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split(),range(20,100,10)))
HUNDREDS=dict(zip("cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos".split(),range(100,1000,100)))
HUNDREDS.update({"duzentas":200,"trezentas":300,"quatrocentas":400,"quinhentas":500,"seiscentas":600,"setecentas":700,"oitocentas":800,"novecentas":900})
def under100(t):
    if len(t)==1:return UNITS.get(t[0],TENS.get(t[0]))
    if len(t)==3 and t[0] in TENS and t[1]=="e" and 1<=UNITS.get(t[2],-1)<=9:
        return TENS[t[0]]+UNITS[t[2]]
def under1000(t):
    if t==["cem"]:return 100
    if t and t[0] in HUNDREDS:
        if len(t)==1:return HUNDREDS[t[0]] if t[0]!="cento" else None
        if t[1]=="e":
            rest=under100(t[2:])
            if rest is not None and rest>0:return HUNDREDS[t[0]]+rest
        return None
    return under100(t)
def cardinal(t):
    if t.count("mil")==1:
        i=t.index("mil");prefix=under1000(t[:i]) if i else 1
        tail=t[i+1:]
        if tail[:1]==["e"]:tail=tail[1:]
        rest=under1000(tail) if tail else 0
        if prefix is not None and prefix>0 and rest is not None and (not t[i+1:] or tail):
            return prefix*1000+rest
        return None
    return under1000(t)
def written(t):
    # Brazilian numeric convention; reject ambiguous malformed separators.
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?",t):return None
    return format(Decimal(t.replace(".","").replace(",","." )).normalize(),"f")

DOCUMENT_ID = re.compile(r"(plp|pec|pdl|mpv|pl)([0-9]{1,8}(?:/[0-9]{4})?)")
DOCUMENT_NUMBER = re.compile(r"[0-9]{1,8}(?:/[0-9]{4})?")
DOCUMENT_PREFIXES = frozenset({"pl", "plp", "pec", "pdl", "mpv"})

def tokens(raw):
    """Return (canonical token, first original index, last original index)."""
    ls=[lex(x) for x in raw];out=[];i=0
    while i<len(ls):
        val=None;end=i+1
        s=ls[i]
        # Group an exact legislative identifier in one span so a fused ASR
        # token and two editorial words share timestamps without overlap.
        fused=DOCUMENT_ID.fullmatch(s)
        if fused:
            out.append(("D:"+fused[1]+":"+fused[2],i,i));i+=1;continue
        if (s in DOCUMENT_PREFIXES and i+1<len(ls)
                and not str(raw[i]).rstrip().endswith((".", "?", "!", ";", ",", ":"))
                and DOCUMENT_NUMBER.fullmatch(ls[i+1])):
            out.append(("D:"+s+":"+ls[i+1],i,i+1));i+=2;continue
        if s.endswith("%"):
            val=written(s[:-1])
            if val is not None:out.append(("N:"+val+"%",i,i));i+=1;continue
        val=written(s)
        if val is None:
            # Never equate standalone um/uma (often an article) with digit 1.
            for j in range(min(len(ls),i+10),i,-1):
                phrase=ls[i:j]
                if phrase in (["um"],["uma"]):continue
                # Do not join across sentence boundaries.
                if any(str(raw[k]).rstrip().endswith((".", "?", "!", ";", ",", ":")) for k in range(i,j-1)):continue
                n=cardinal(phrase)
                if n is not None:val=str(n);end=j;break
        if val is not None:
            if ls[end:end+2]==["por","cento"]:val+="%";end+=2
            elif ls[end:end+1]==["%"]:val+="%";end+=1
            out.append(("N:"+val,i,end-1));i=end;continue
        cleaned="".join(c for c in s if c.isalnum())
        if cleaned:out.append((cleaned,i,i))
        elif s=="%":out.append(("%",i,i))
        i+=1
    return out
def quantities(seq):
    # Keep scale words attached so 15 million != 15 billion; IDs stay exact.
    result=[]
    for i,(v,_,__) in enumerate(seq):
        if v.startswith("D:"):
            result.append((v,""))
        elif v.startswith("N:"):
            suffix=seq[i+1][0] if i+1<len(seq) else ""
            if suffix in {"milhao","milhoes","bilhao","bilhoes","trilhao","trilhoes"}:
                suffix={"milhoes":"milhao","bilhoes":"bilhao","trilhoes":"trilhao"}.get(suffix,suffix)
            else:suffix=""
            result.append((v,suffix))
    return result

"""Editorial text is authoritative; ASR provides timing only.
Bounded estimates for short disagreements are explicitly audited. The
independent audio review must still confirm what was actually spoken.
"""
import difflib,math,re
from bisect import bisect_right
from .reel_alignment import assess,AlignmentError
from .reel_numbers import tokens
REVISION="editorial-caption-v1"
CRITICAL={"nao","nunca","jamais","sem","nem","mais","menos","antes","depois","contra","proibe","permite","aprovado","rejeitado"}
def timed_captions(script,shots,words,duration):
    check=assess(script,shots,words,duration)
    if check["reason"]!="accepted":raise AlignmentError(check["reason"])
    raw=[];ref=[]
    for line in script.strip().splitlines():
        offset=len(raw);parts=line.split();raw.extend(parts)
        ref.extend((v,a+offset,b+offset) for v,a,b in tokens(parts))
    if [i for _,a,b in ref for i in range(a,b+1)]!=list(range(len(raw))):
        raise AlignmentError("unrepresented editorial text")
    obs=tokens([w["text"] for w in words])
    m=difflib.SequenceMatcher(a=[v for v,_,__ in ref],b=[v for v,_,__ in obs],autojunk=False)
    aligned=[];estimates=[]
    def span(a,b,s,e,mode):
        if not all(map(math.isfinite,(s,e))) or s<0 or e<=s or e>duration+.25:
            raise AlignmentError("invalid editorial caption timestamp")
        e=min(e,duration)
        if e<=s:raise AlignmentError("caption outside narration")
        text=" ".join(raw[ref[a][1]:ref[b-1][2]+1])
        # One exact numeric token may cover several spoken words. Display the
        # same editorial value in readable digits without inventing precision.
        if b-a==1 and ref[a][0].startswith("N:"):
            v=ref[a][0][2:];suffix=re.search(r"[.,;:!?]+$",text)
            # Preserve decimal comma, and preserve the final punctuation.
            text=v.replace(".",",")+(suffix.group() if suffix else "")
        elif b-a!=1:raise AlignmentError("unexpected multi-token caption span")
        aligned.append({"text":text,"start":s,"end":e,"reference_start":ref[a][1],"reference_end":ref[b-1][2],"timing":mode})
    for kind,a,b,c,d in m.get_opcodes():
        if kind=="equal":
            for i,j in zip(range(a,b),range(c,d)):
                _,x,y=obs[j]
                span(i,i+1,words[x]["start"],words[y]["end"],"observed")
            continue
        lhs=[v for v,_,__ in ref[a:b]];rhs=[v for v,_,__ in obs[c:d]]
        if any(v.startswith(("N:","D:")) or v in CRITICAL for v in lhs+rhs):
            raise AlignmentError("critical caption disagreement")
        if max(b-a,d-c)>2:raise AlignmentError("caption disagreement too long")
        # Insertion is not displayed, but must be reviewed as a possible
        # difference between the spoken narration and the approved manuscript.
        if c<d:
            s=words[obs[c][1]]["start"];e=words[obs[d-1][2]]["end"]
        else:
            s=words[obs[c-1][2]]["end"] if c else 0.
            e=words[obs[c][1]]["start"] if c<len(obs) else duration
            # A missing ASR token can have no explicit pause. Estimate from a
            # small bounded portion of the surrounding timings; never reorder.
            if e-s<.07:
                s=max(0.,s-.12);e=min(duration,max(s+.07,e))
        if e-s>1.5 or e<=s:raise AlignmentError("unbounded caption estimate")
        estimates.append({"kind":kind,"expected":lhs,"recognized":rhs,"start":s,"end":e})
        for i in range(a,b):
            span(i,i+1,s+(e-s)*(i-a)/(b-a),s+(e-s)*(i-a+1)/(b-a),"estimated")
    if not aligned:raise AlignmentError("empty editorial captions")
    # Resolve small ASR boundary overlaps by shortening the prior interval.
    for i in range(1,len(aligned)):
        prev,cur=aligned[i-1],aligned[i]
        if cur["start"]<=prev["start"]:
            raise AlignmentError("caption timestamp order")
        if prev["end"]>cur["start"]:prev["end"]=cur["start"]
        if prev["end"]<=prev["start"]:raise AlignmentError("zero caption duration")
    if [i for w in aligned for i in range(w["reference_start"],w["reference_end"]+1)]!=list(range(len(raw))):
        raise AlignmentError("caption coverage")
    # Verify all displayed text against the reference, including punctuation,
    # accents and exact numeric rendering; no ASR spelling in the output.
    for w in aligned:
        original=" ".join(raw[w["reference_start"]:w["reference_end"]+1])
        if w["text"]!=original:
            if tokens(original.split())[0][0]!=tokens(w["text"].split())[0][0] or not tokens(original.split())[0][0].startswith("N:"):
                raise AlignmentError("caption text mismatch")
    return aligned,{"revision":REVISION,"source":"editorial_script","word_coverage":1.0,
                    "requires_audio_review":True,"estimates":estimates}

def phrase_groups(words):
    """Group timing tokens into short readable phrases, never using ASR spelling."""
    groups=[]; run=[]
    for word in words:
        if run and (len(run)>=7 or len(" ".join(w["text"] for w in run+[word]))>34
                    or word["start"]-run[-1]["end"]>.45):
            groups.append(run); run=[]
        run.append(word)
        if word["text"].endswith((".", "?", "!", ";", ":")):
            groups.append(run); run=[]
    if run:groups.append(run)
    return [([w["text"] for w in group],group) for group in groups]

class ProgressiveCaptions:
    """Return the phrase layout and count of display words already spoken.

    One audio span may represent multiple editorial words or one number.
    Start times come from aligned speech, never from a fixed character rate.
    """
    def __init__(self, groups):
        self.groups = [(" ".join(text), tuple(w["start"] for w in spans),
                        tuple(len(" ".join(text[:i + 1]).split()) for i in range(len(text))),
                        spans[-1]["end"]) for text, spans in groups]
        self.starts = [starts[0] for _, starts, _, _ in self.groups]

    def at(self, t):
        i = bisect_right(self.starts, t) - 1
        if i < 0:
            return None
        text, starts, counts, end = self.groups[i]
        # Give the last line reading time, but don't hang onto a stale line through a pause.
        if i < len(self.groups) - 1 and t > end + .42:
            return None
        return text, counts[bisect_right(starts, t) - 1]

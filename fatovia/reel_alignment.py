"""Pure, fail-closed speech alignment; no TTS, network or publication."""
import difflib
import math
import unicodedata

MIN_MATCH = .94

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold())
                   if c.isalnum() and not unicodedata.combining(c))

class AlignmentError(ValueError):
    pass

def assess(script, shots, words, duration):
    ref, owners = [], []
    lines = script.strip().splitlines()
    if len(lines)!=shots or not math.isfinite(duration) or duration<=0:
        return {"reason":"invalid_plan","ratio":0.0}
    for i,line in enumerate(lines):
        for w in line.split():
            if norm(w):
                ref.append(norm(w)); owners.append(i)
    if not ref or not words:
        return {"reason":"empty_transcription","ratio":0.0}
    prev=-1.0
    for w in words:
        start,end=w["start"],w["end"]
        if not (math.isfinite(start) and math.isfinite(end) and 0<=start<end<=duration+.25 and start>=prev):
            return {"reason":"invalid_timestamps","ratio":0.0}
        prev=start
    m=difflib.SequenceMatcher(a=ref,b=[norm(w["text"]) for w in words],autojunk=False)
    ratio=m.ratio()
    result={"ratio":ratio,"reference_words":len(ref),"recognized_words":len(words)}
    if ratio<MIN_MATCH:
        return {**result,"reason":"ASR disagreement"}
    matches={a+j:b+j for a,b,n in m.get_matching_blocks() for j in range(n)}
    starts=[]
    for i in range(shots):
        hits=[words[matches[j]]["start"] for j,k in enumerate(owners) if k==i and j in matches]
        if not hits:
            return {**result,"reason":"missing aligned shot","shot":i}
        starts.append(min(hits))
    starts[0]=0.0
    if any(b-a<.4 for a,b in zip(starts,starts[1:])) or duration-starts[-1]<.4:
        return {**result,"reason":"shot overlap"}
    return {**result,"reason":"accepted","starts":starts}

def recover(script, shots, duration, transcribe, record):
    """At most two ASR passes over the same audio; never accept a lower threshold."""
    attempts=[]
    for name,options in (
        ("baseline",{"beam_size":5}),
        ("independent_segments",{"beam_size":8,"condition_on_previous_text":False}),
    ):
        words=transcribe(**options)
        result=assess(script,shots,words,duration)
        attempts.append({"pass":name,**result})
        record({"status":"accepted" if result["reason"]=="accepted" else "rejected",
                "minimum_match":MIN_MATCH,"attempts":attempts})
        if result["reason"]=="accepted":
            return words,result["starts"],result["ratio"],name
    raise AlignmentError("ASR alignment failed after two passes: "+attempts[-1]["reason"])

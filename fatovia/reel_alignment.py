"""Pure, fail-closed speech alignment; no TTS, network or publication."""
import difflib
import math
import unicodedata
from .reel_numbers import tokens,quantities

MIN_MATCH = .94

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold())
                   if c.isalnum() and not unicodedata.combining(c))

class AlignmentError(ValueError):
    def __init__(self,message,diagnostic=None):
        super().__init__(message)
        self.diagnostic=diagnostic

def recovery_diagnostic(reason,attempt,accepted):
    """Explain locally observed outcomes without authorizing an upstream call."""
    causes={"invalid_plan":"invalid_plan","empty_transcription":"empty_transcription",
            "invalid_timestamps":"invalid_timestamps","numeric disagreement":"numeric_disagreement",
            "ASR disagreement":"transcript_disagreement","missing aligned shot":"missing_aligned_shot",
            "shot overlap":"shot_overlap"}
    next_action=("continue_media_checks" if accepted else
                 "stop_invalid_plan" if reason=="invalid_plan" else
                 "retry_local_asr_same_audio" if attempt==1 else
                 "compare_script_and_audio" if reason=="numeric disagreement" else
                 "review_alignment_before_rerender")
    return {"stage":"audio_alignment","reason_code":"accepted" if accepted else causes[reason],
            "next_action":next_action,"attempt":attempt,"attempt_limit":2,"external_calls":0,
            "audio_reuse":True,"publication_authorized":False}

def assess(script, shots, words, duration):
    reference, owners = [], []
    lines = script.strip().splitlines()
    if len(lines)!=shots or not math.isfinite(duration) or duration<=0:
        return {"reason":"invalid_plan","ratio":0.0}
    for i,line in enumerate(lines):
        for v,_,__ in tokens(line.split()):
            reference.append(v); owners.append(i)
    if not reference or not words:
        return {"reason":"empty_transcription","ratio":0.0}
    prev=-1.0
    for w in words:
        start,end=w["start"],w["end"]
        if not (math.isfinite(start) and math.isfinite(end) and 0<=start<end<=duration+.25 and start>=prev):
            return {"reason":"invalid_timestamps","ratio":0.0}
        prev=start
    recognized=tokens([w["text"] for w in words])
    observed=[v for v,_,__ in recognized]
    expected_numbers=quantities([(v,0,0) for v in reference]); observed_numbers=quantities(recognized)
    raw_ratio=difflib.SequenceMatcher(a=[norm(w) for w in script.split() if norm(w)],b=[norm(w["text"]) for w in words if norm(w["text"])],autojunk=False).ratio()
    m=difflib.SequenceMatcher(a=reference,b=observed,autojunk=False)
    ratio=m.ratio()
    result={"ratio":ratio,"raw_ratio":raw_ratio,"normalization":"pt-cardinal-doc-v2","reference_words":len(reference),"recognized_words":len(observed),"expected_quantities":expected_numbers,"recognized_quantities":observed_numbers,
            "transcript":" ".join(w["text"] for w in words),"differences":[{"kind":k,"expected":reference[a:b],"recognized":observed[c:d]} for k,a,b,c,d in m.get_opcodes() if k!="equal"]}
    if expected_numbers!=observed_numbers:
        return {**result,"reason":"numeric disagreement"}
    if ratio<MIN_MATCH:
        return {**result,"reason":"ASR disagreement"}
    matches={a+j:b+j for a,b,n in m.get_matching_blocks() for j in range(n)}
    starts=[]
    for i in range(shots):
        hits=[words[recognized[matches[j]][1]]["start"] for j,k in enumerate(owners) if k==i and j in matches]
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
        accepted=result["reason"]=="accepted"
        diagnostic=recovery_diagnostic(result["reason"],len(attempts),accepted)
        record({"status":"accepted" if accepted else "rejected",
                "minimum_match":MIN_MATCH,"attempts":attempts,"diagnostic":diagnostic})
        if accepted:
            return words,result["starts"],result["ratio"],name
        if result["reason"]=="invalid_plan":
            raise AlignmentError("ASR alignment failed: invalid_plan",diagnostic)
    raise AlignmentError("ASR alignment failed after two passes: "+attempts[-1]["reason"],diagnostic)

"""Choose an editorial approach from documented topic signals, not card text.

Scores are transparent editorial heuristics, not empirical engagement predictions.
A manuscript must actually exist for a chosen approach; never manufacture facts.
"""
MODES={
    "perspectives":("stakeholders","tradeoff","daily_life"),
    "discovery":("contradiction","curiosity","tradeoff"),
    "investigation":("evidence","mechanism","curiosity"),
    "thought_experiment":("hypothesis","tradeoff","mechanism"),
    "history":("history","mechanism","evidence"),
    "perception_reality":("contradiction","evidence","daily_life"),
}
SIGNALS=set(sum(MODES.values(),()))
def rank(signals):
    if not isinstance(signals,dict) or any(k not in SIGNALS or type(v) is not int or not 0<=v<=5 for k,v in signals.items()):
        raise ValueError("invalid editorial signals")
    return sorted(MODES,key=lambda mode:(-sum(signals.get(k,0) for k in MODES[mode]),mode))

def choose(row):
    """Choose among actual authored alternatives. Explicit creative exceptions permitted."""
    signals=row.get("signals",{})
    order=rank(signals)
    variants=[row,*row.get("alternatives",[])]
    eligible=[]
    for v in variants:
        mode=v.get("approach","perspectives")
        if mode not in MODES:
            if not isinstance(v.get("approach_reason"),str) or not v["approach_reason"].strip():
                raise ValueError("custom approach requires rationale")
            if v.get("creative_override") is not True:
                raise ValueError("custom approach requires explicit editorial decision")
        if v.get("creative_override") is True and not str(v.get("approach_reason","")).strip():
            raise ValueError("creative override requires rationale")
        eligible.append((v,mode))
    chosen,mode=min(eligible,key=lambda x:(0 if x[0].get("creative_override") is True else 1,order.index(x[1]) if x[1] in order else len(order)))
    result={**row,**chosen}
    result.pop("alternatives",None)
    result["approach"]=mode
    result["approach_reason"]=result.get("approach_reason") or "Abordagem disponível com melhor adequação aos sinais editoriais."
    return result

import re
from zoneinfo import ZoneInfo
def exact_recovery_packet(packet,artifact,day,slug,expected,root=".",now=None):
    """Fail closed: a stale dispatch cannot review a different row or proof."""
    from .muse_proof_index import checked_record, reviewed, artifact_name
    from .muse_audit_backoff import load
    from datetime import datetime
    now=now or datetime.now(ZoneInfo("America/Sao_Paulo"))
    if day!=now.date().isoformat() or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",slug) or not re.fullmatch(r"[a-f0-9]{64}",expected):
        return None
    rows=[r for r in packet["pieces"] if r["slug"]==slug and r["day"]==day and not r["problems"]]
    if len(rows)!=1 or artifact_name(rows[0])!=artifact:return None
    row=rows[0];proof=checked_record(root,row)
    if not proof or proof["manifest_sha256"]!=expected or reviewed(root,row,proof):return None
    receipt=load(root,row,expected)
    try:
        if not receipt or receipt["publish_allowed"] is not False or datetime.fromisoformat(receipt["next_retry_at"])>now:return None
    except (ValueError,TypeError,KeyError):return None
    return {**packet,"pieces":[row]}


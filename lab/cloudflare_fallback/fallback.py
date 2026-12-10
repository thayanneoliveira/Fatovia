"""Isolated author experiment: no production file, reviewer or publisher access."""
import hashlib
import json
import re
import secrets
import sqlite3
from contextlib import closing

import requests

MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
MAX_BYTES = 1_000_000


class ProviderError(RuntimeError):
    def __init__(self, code, status=None):
        self.code = code
        self.status = status
        super().__init__(code)


def dumps(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(dumps(value).encode()).hexdigest()


def cloudflare_json(*, account, token, free_verifier, prompt, packet, schema, session=requests):
    # A catalogued model or an account that has a free tier offer is not evidence
    # that THIS account is Free. No data-plane request if that proof is missing.
    if not isinstance(account,str) or not re.fullmatch(r"[0-9a-f]{32}",account) or not token:
        raise ProviderError("missing_provider_configuration")
    if free_verifier(account,token)!="workers_free_no_overage":
        raise ProviderError("free_plan_unverified")
    text=dumps({"evidence_packet":packet,"required_response_schema":schema})
    if len(text.encode())>40_000 or len(prompt.encode())>16_000:
        raise ProviderError("bounded_prompt_exceeded")
    endpoint=f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{MODEL}"
    try:
        with session.post(endpoint,headers={"Authorization":"Bearer "+token},
                          json={"messages":[{"role":"system","content":prompt+"\nResponda só um objeto JSON, sem Markdown."},
                                            {"role":"user","content":text}],"stream":False,
                                "max_tokens":3400,"temperature":0.2},
                          timeout=(8,120),allow_redirects=False,stream=True) as response:
            if response.status_code!=200:
                raise ProviderError("provider_http_error",response.status_code)
            data=bytearray()
            for chunk in response.iter_content(16_384):
                data.extend(chunk)
                if len(data)>MAX_BYTES:
                    raise ProviderError("provider_response_limit")
    except requests.RequestException:
        raise ProviderError("provider_transport_unknown") from None
    try:
        outer=json.loads(data)
        if outer.get("success") is not True:
            raise ValueError
        raw=outer["result"]["response"]
        parsed=json.loads(raw) if isinstance(raw,str) else raw
        if not isinstance(parsed,dict):
            raise ValueError
    except (ValueError,UnicodeError,TypeError,AttributeError,KeyError):
        raise ProviderError("provider_json_invalid") from None
    return parsed


class Journal:
    """Stages exact packet and finite attempt claim before every external operation."""
    def __init__(self,path):
        self.path=path
        with closing(self.connect()) as c,c:
            c.execute("""CREATE TABLE IF NOT EXISTS checkpoint (
                    key TEXT PRIMARY KEY, packet TEXT NOT NULL, sha TEXT NOT NULL,
                    format TEXT NOT NULL, expires INTEGER NOT NULL, next_at INTEGER NOT NULL,
                    phase TEXT NOT NULL DEFAULT 'gemini', phase_state TEXT NOT NULL DEFAULT 'waiting',
                    attempt INTEGER NOT NULL DEFAULT 0, version INTEGER NOT NULL DEFAULT 0,
                    output TEXT)""")

    def connect(self):
        c=sqlite3.connect(self.path,timeout=3)
        c.row_factory=sqlite3.Row
        return c

    def enqueue(self,fmt,packet,deadline,now,*,gemini_disabled=False):
        if fmt not in ("reel","carousel") or deadline<=now or not packet:
            raise ValueError("invalid laboratory job")
        sha=digest(packet)
        key=f"{fmt}:{sha}"
        with closing(self.connect()) as c,c:
            c.execute("INSERT OR IGNORE INTO checkpoint (key,packet,sha,format,expires,next_at,phase) VALUES (?,?,?,?,?,?,?)",
                      (key,dumps(packet),sha,fmt,deadline,now,"backup" if gemini_disabled else "gemini"))
        return key

    def read(self,key):
        with closing(self.connect()) as c:
            row=c.execute("SELECT * FROM checkpoint WHERE key=?",(key,)).fetchone()
            return dict(row) if row else None

    def tick(self,key,now,*,gemini,backup,validate,source_still_exact,budget_ok,jitter=None):
        # expiry, free allowance, and exact-source predicates are injected for isolated fast replay.
        jitter=jitter or (lambda:secrets.randbelow(11))
        row=self.read(key)
        if not row or row["phase_state"]!="waiting" or row["next_at"]>now:
            return "nothing_due"
        def finish(state,**fields):
            with closing(self.connect()) as c,c:
                names=list(fields)
                params=[fields[n] for n in names]
                return c.execute("UPDATE checkpoint SET phase_state=?,version=version+1"+
                    "".join(","+n+"=?" for n in names)+" WHERE key=? AND version=?",
                    (state,*params,key,row["version"])).rowcount==1
        if now>=row["expires"]:
            return "expired" if finish("expired") else "nothing_due"
        if not budget_ok(row["phase"]):
            return "free_budget_unverified"
        packet=json.loads(row["packet"])
        if digest(packet)!=row["sha"] or not source_still_exact(packet):
            return "source_changed" if finish("source_changed") else "nothing_due"
        if not finish("claimed",attempt=row["attempt"]+1):
            return "nothing_due"
        row["version"]+=1
        try:
            raw=(gemini if row["phase"]=="gemini" else backup)(row["format"],packet)
        except ProviderError as error:
            if error.status!=503:
                finish("blocked")
                return error.code
            if row["phase"]=="backup":
                finish("provider_unavailable")
                return "provider_unavailable"
            cap=2 if row["format"]=="reel" else 1
            switch=row["attempt"]+1>=cap
            delay=(40 if switch else 15)+min(10,max(0,int(jitter())))
            finish("waiting",phase="backup" if switch else "gemini",next_at=now+delay)
            return "deferred_503"
        try:
            output=validate(row["format"],raw,packet)
            if not isinstance(output,dict) or output.get("publish_allowed") is not False:
                raise ValueError("draft must be private")
        except (ValueError,TypeError,KeyError):
            finish("rejected")
            return "rejected"
        finish("pending_independent_review",output=dumps(output))
        return "pending_independent_review"

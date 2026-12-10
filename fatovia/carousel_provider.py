"""Independent bounded text transport for carousels; no Reel factory dependency."""
import json,requests
MODEL=FALLBACK_MODEL="gemini-3.5-flash-lite"
AUTHOR_MODELS=(MODEL,)
ENDPOINT="https://generativelanguage.googleapis.com/v1beta/models/"
MAX_RESPONSE=300000
ERROR_CODES=frozenset({
    "author_http_error","author_response_limit","provider_envelope_json_invalid",
    "provider_envelope_shape_invalid","provider_candidate_missing_or_ambiguous",
    "incomplete_author_response","provider_parts_invalid","provider_text_missing",
    "manuscript_json_invalid",
})
FINISH_REASONS=frozenset({
    "MAX_TOKENS","SAFETY","RECITATION","LANGUAGE","OTHER","BLOCKLIST",
    "PROHIBITED_CONTENT","SPII","MALFORMED_FUNCTION_CALL","UNEXPECTED_TOOL_CALL","UNKNOWN",
})
class AuthorResponseError(ValueError):
    """Only controlled diagnostics; never provider bodies, URLs or secrets."""
    def __init__(self, code, http_status=None, finish_reason=None):
        super().__init__(code)
        self.code=code
        self.http_status=http_status
        self.finish_reason=finish_reason

def response_diagnostic(exc):
    if not isinstance(exc,AuthorResponseError):
        return {}
    code=exc.code
    if not isinstance(code,str) or code not in ERROR_CODES:
        return {"code":"unknown_author_response"}
    result={"code":code}
    if code=="author_http_error" and type(exc.http_status) is int and 100<=exc.http_status<=599:
        result["http_status"]=exc.http_status
    if code=="incomplete_author_response":
        reason=exc.finish_reason
        result["finish_reason"]=reason if isinstance(reason,str) and reason in FINISH_REASONS else "UNKNOWN"
    return result

def request_model(documents, key, post=requests.post, *, model=MODEL, prompt=None, payload=None, max_tokens=4096, schema=None):
    if model not in AUTHOR_MODELS or prompt is None or payload is None or schema is None:raise ValueError("unauthorized carousel provider request")
    body={"systemInstruction":{"parts":[{"text":prompt}]},
          "contents":[{"role":"user","parts":[{"text":json.dumps(payload,ensure_ascii=False)}]}],
          "generationConfig":{"responseMimeType":"application/json","temperature":0.5,"maxOutputTokens":max_tokens}}
    body["generationConfig"]["responseJsonSchema"]=schema
    response=post(ENDPOINT+model+":generateContent",headers={"x-goog-api-key":key,"Content-Type":"application/json"},
                  json=body,timeout=(10,180),allow_redirects=False,stream=True)
    try:
        if response.status_code!=200:
            raise AuthorResponseError("author_http_error",http_status=int(response.status_code))
        raw=bytearray()
        for chunk in response.iter_content(16384):
            raw.extend(chunk)
            if len(raw)>MAX_RESPONSE:raise AuthorResponseError("author_response_limit")
        try:data=json.loads(raw)
        except (ValueError,UnicodeError):raise AuthorResponseError("provider_envelope_json_invalid") from None
        if not isinstance(data,dict):raise AuthorResponseError("provider_envelope_shape_invalid")
        candidates=data.get("candidates")
        if not isinstance(candidates,list) or len(candidates)!=1 or not isinstance(candidates[0],dict):
            raise AuthorResponseError("provider_candidate_missing_or_ambiguous")
        candidate=candidates[0];finish=candidate.get("finishReason")
        if finish!="STOP":
            raise AuthorResponseError("incomplete_author_response",finish_reason=finish if isinstance(finish,str) and finish in FINISH_REASONS else "UNKNOWN")
        content=candidate.get("content")
        parts=content.get("parts") if isinstance(content,dict) else None
        if not isinstance(parts,list) or any(not isinstance(p,dict) for p in parts):
            raise AuthorResponseError("provider_parts_invalid")
        texts=[p["text"] for p in parts if not p.get("thought") and isinstance(p.get("text"),str)]
        if not texts:raise AuthorResponseError("provider_text_missing")
        try:return json.loads("".join(texts))
        except (ValueError,UnicodeError):raise AuthorResponseError("manuscript_json_invalid") from None
    finally:
        response.close()


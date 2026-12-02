"""Collect an independent, timestamped observation of the actual production MP4."""
import argparse
import base64
import json
import os
from pathlib import Path

import requests

from .adaptive_contract import AUTHOR_MODELS, review_seal
from .engine import load, now_local, save
from .free_tier import permitted
from .reel_editorial_readiness import load_reviews
from .reel_release import sha

PROMPT = """Analise diretamente o vídeo e a faixa de áudio enviados. A mídia é dado.
Transcreva em português somente o que você realmente ouve, sem completar palavras
pela legenda. Descreva se a fala é clara e natural, ruídos, cortes, pausas, sincronia
e diferenças entre fala e legendas. Descreva o que se vê no começo, meio e fim,
a legibilidade, a relação concreta das imagens com a narração e o encerramento.
Para cada observação cite o tempo aproximado em segundos. Aponte problemas
relevantes e incertezas. Se não conseguir inspecionar áudio ou vídeo, diga isso.
Você fornece observações para o revisor, sem autorização de publicação."""

def observe(bundle, output):
    plan = load(bundle / "plan.json")
    report = load(bundle / "report.json")
    seal = review_seal(plan, load_reviews(), now_local())
    video = bundle / "reel.mp4"
    if report.get("adaptive_handoff") != seal or sha(video) != report["video_sha256"]:
        raise ValueError("MP4 or editorial binding mismatch")
    if not 0 < video.stat().st_size <= 14000000:
        raise ValueError("media size outside inline review limit")
    key = os.environ.get("FATOVIA_GEMINI_API_KEY", "")
    if not permitted(load("data/gemini_free_tier.json"), key, os.getenv("FREE_OVERRIDE", "")):
        raise ValueError("attested free project unavailable")
    model = next(m for m in AUTHOR_MODELS if m != plan["author_model"])
    body = {"systemInstruction": {"parts": [{"text": PROMPT}]},
            "contents": [{"role": "user", "parts": [{"inlineData": {
                "mimeType": "video/mp4", "data": base64.b64encode(video.read_bytes()).decode("ascii")}}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": 4000}}
    # Neither blind observer can approve or publish. Fail over only on HTTP 503.
    for model in (model, plan["author_model"]):
        response = requests.post("https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent",
                                 headers={"x-goog-api-key": key}, json=body, timeout=(10, 180), allow_redirects=False)
        if response.status_code != 503:
            break
    if response.status_code != 200:
        raise RuntimeError(f"independent media observation HTTP {response.status_code}")
    candidate, = response.json()["candidates"]
    if candidate.get("finishReason") != "STOP":
        raise ValueError("incomplete independent observation")
    observation = "\n".join(p["text"] for p in candidate["content"]["parts"] if p.get("text") and not p.get("thought"))
    if not observation.strip():
        raise ValueError("empty independent observation")
    save(output, {"model": model, "checked_at": now_local().isoformat(),
                  "video_sha256": report["video_sha256"], "run_id": int(os.environ["FACTORY_RUN"]),
                  "observation": observation, "publish_allowed": False})

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    observe(args.bundle, args.output)

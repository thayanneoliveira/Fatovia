"""Fail closed on the exact preview identity before TTS and after rendering."""
import argparse,hashlib,json
from pathlib import Path
EXPECTED_ID="preview:rare-earths-20261128"
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(path,final=False):
    path=Path(path);plan=json.loads(path.read_text(encoding="utf-8"))
    if (plan.get("id"),plan.get("scope"),plan.get("publish_allowed"),plan.get("voice"),plan.get("visual_revision"))!=(EXPECTED_ID,"private_preview_only",False,"Algenib","V6"):
        raise ValueError("wrong private preview identity")
    if sha(path.parent/"script.txt")!=plan.get("script_sha256"):
        raise ValueError("preview script mismatch")
    if final:
        report=json.loads((path.parent/"report.json").read_text(encoding="utf-8"))
        if (report.get("publish_allowed") is not False or report.get("script_sha256")!=plan["script_sha256"]
            or report.get("video_sha256")!=sha(path.parent/"reel.mp4") or report.get("asr_match",0)<.94
            or report.get("voice")!="Algenib" or report.get("visual_revision")!="V6"):
            raise ValueError("preview final media mismatch")
    return plan["id"]
def main():
    p=argparse.ArgumentParser();p.add_argument("path");p.add_argument("--final",action="store_true");a=p.parse_args()
    print(verify(a.path,a.final))
if __name__=="__main__":main()

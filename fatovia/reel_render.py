"""Render reviewed-plan draft with sealed Algenib audio; no publish or approval."""
import argparse,bisect,hashlib,json,math,subprocess,wave
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from .v5_legacy.kinetic_captions import CaptionStyle, KineticCaptions
from .reel_art import scene,VisualIntentError
from .narration import generate
from .reel_alignment import norm,recover,AlignmentError
from .reel_captions import phrase_groups,timed_captions,REVISION as CAPTION_REVISION
from .engine import save,load
W,H,FPS=1080,1920,24
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def record_media_failure(out,plan,audio_hash,diagnostic):
    """Private handoff for a supervisor; never a release or retry authorization."""
    save(Path(out)/"media_recovery.json",{
        "revision":"reel-media-recovery-v1","status":"blocked",
        "id":plan["id"],"version":plan["version"],
        "script_sha256":plan["script_sha256"],"audio_sha256":audio_hash,
        "diagnostic":diagnostic,"publish_allowed":False,
    })

def render(plan,audio,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    from .adaptive_contract import adaptive, review_seal, policy_check
    from .reel_editorial_readiness import load_reviews
    from .engine import now_local
    handoff=None
    if adaptive(plan):
        policy_check(load("data/multiformat_experiment.json"))
        handoff=review_seal(plan,load_reviews(),now_local())
    seal=load(audio.with_suffix(".json"))
    if seal["voice"]!="Algenib" or seal["sha256"]!=sha(audio):raise ValueError("audio seal")
    with wave.open(str(audio)) as f:duration=f.getnframes()/f.getframerate()
    if not 15<=duration<=118.4:raise ValueError("duration out of bounds")
    pcm=subprocess.check_output(["ffmpeg","-v","error","-i",str(audio),"-ac","1","-ar","16000","-f","f32le","-"])
    from faster_whisper import WhisperModel
    model=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=4)
    def transcribe(**options):
        segments,_=model.transcribe(np.frombuffer(pcm,dtype="<f4").copy(),language="pt",word_timestamps=True,**options)
        return [dict(text=w.word.strip(),start=float(w.start),end=float(w.end)) for seg in segments for w in seg.words if (norm(w.word) or w.word.strip()=="%") and w.end>w.start]
    def record(result):
        save(out/"alignment.json",{"audio_sha256":seal["sha256"],"script_sha256":plan["script_sha256"],"publish_allowed":False,**result})
    try:
        words,starts,asr_match,asr_pass=recover(plan["script"],len(plan["shots"]),duration,transcribe,record)
    except AlignmentError as exc:
        if exc.diagnostic is not None:
            record_media_failure(out,plan,seal["sha256"],exc.diagnostic)
        raise
    editorial_words,caption_audit=timed_captions(plan["script"],len(plan["shots"]),words,duration)
    save(out/"captions.json",{"script_sha256":plan["script_sha256"],"audio_sha256":seal["sha256"],"words":editorial_words,**caption_audit})
    cap=KineticCaptions(phrase_groups(editorial_words),W,H,
        CaptionStyle(baseline_fraction=.77, width_fraction=.75, max_words=7, phrase_display=True))
    logo=Path("assets/fatovia-approved.png")
    if sha(logo)!="df41d13bb11db469d2850c69c0ece41eeb7e33a262e7622b59afb21ef81c7ce6":raise ValueError("logo mismatch")
    closing=Image.new("RGB",(W,H),"#142f29");lg=Image.open(logo).convert("RGBA");lg.thumbnail((460,460));closing.paste(lg,((W-lg.width)//2,(H-lg.height)//2),lg)
    # Keep partial encoding out of the artifact. Promote only verified bytes.
    with TemporaryDirectory(dir=out.parent,prefix="fatovia-render-") as scratch:
        frames=math.ceil((duration+1.5)*FPS);target=Path(scratch)/"reel.mp4"
        cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(audio),"-map","0:v","-map","1:a","-af","loudnorm=I=-16:TP=-1.5:LRA=11,apad","-t",str(frames/FPS),"-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-threads","4","-c:a","aac","-ar","48000","-ac","2","-b:a","160k","-movflags","+faststart",str(target)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);thumb=[];old=-1
        try:
            for f in range(frames):
                t=f/FPS;i=max(0,bisect.bisect_right(starts,t)-1)
                im=closing if t>=duration else scene(plan,i,t-starts[i])
                if t<duration:
                    cap.draw(im,t)
                    if i!=old:
                        thumb.append(im.resize((180,320),Image.Resampling.LANCZOS));old=i
                proc.stdin.write(im.tobytes())
        except VisualIntentError as exc:
            record_media_failure(out,plan,seal["sha256"],exc.diagnostic)
            raise
        finally:
            try:
                proc.stdin.close()
            finally:
                code=proc.wait()
        if code:raise RuntimeError("encoding failed")
        subprocess.run(["ffmpeg","-v","error","-i",str(target),"-f","null","-"],check=True)
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(target)]))["streams"]
        v=next(s for s in probe if s["codec_type"]=="video");a=next(s for s in probe if s["codec_type"]=="audio")
        if (v["width"],v["height"],v["avg_frame_rate"],v["codec_name"],a["codec_name"],a["channels"])!=(1080,1920,"24/1","h264","aac",2) or abs(float(v["duration"])-float(a["duration"]))>.15:raise ValueError("A/V specs")
        samples=np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",str(target),"-map","0:a:0","-ac","1","-ar","16000","-f","f32le","-"]),dtype="<f4")
        rms=float(np.sqrt(np.mean(samples**2)));peak=float(np.max(np.abs(samples)))
        if not .025<rms<.4 or peak>=1 or len(thumb)!=len(plan["shots"]):raise ValueError("audio or shot gate")
        final=out/"reel.mp4"
        target.replace(final)
    target=final
    sheet=Image.new("RGB",(180*6,320*math.ceil(len(thumb)/6)),"#142f29")
    for i,im in enumerate(thumb):sheet.paste(im,(180*(i%6),320*(i//6)))
    sheet.save(out/"storyboard.jpg",quality=94)
    save(out/"report.json",{**({"adaptive_handoff":handoff} if handoff else {}),"status":"draft_requires_independent_review","publish_allowed":False,"video_sha256":sha(target),"audio_sha256":sha(audio),"script_sha256":plan["script_sha256"],"caption_sha256":hashlib.sha256(plan["caption"].encode()).hexdigest(),"caption_revision":CAPTION_REVISION,"caption_source":"editorial_script","caption_word_coverage":1.0,"captions_sha256":sha(out/"captions.json"),"asr_match":asr_match,"asr_pass":asr_pass,"word_count":len(words),"shots":len(thumb),"duration":frames/FPS,"resolution":[W,H],"fps":FPS,"rms":rms,"peak":peak,"voice":"Algenib","visual_revision":"V6","logo_sha256":sha(logo)})
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);ap.add_argument("--cache",type=Path,required=True);args=ap.parse_args()
    plan=load(args.out/"plan.json")
    from .adaptive_contract import adaptive, review_seal, policy_check
    from .reel_editorial_readiness import load_reviews
    from .engine import now_local
    if adaptive(plan):
        policy_check(load("data/multiformat_experiment.json"))
        review_seal(plan,load_reviews(),now_local())
    from .politizei import accepts
    if not accepts({**plan,"format":"reel"},now_local()):raise ValueError("missing current Politizei manuscript")
    audio=generate(plan["script"],args.cache)
    render(plan,audio,args.out)
if __name__=="__main__":main()

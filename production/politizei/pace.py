from pathlib import Path
from fatovia.narration import validate_wav
from fatovia.reel_alignment import assess
from fatovia.muse_package import sha
import subprocess,json,sys

def pace(fp,script):
    dur=validate_wav(fp.read_bytes())['duration_seconds']
    rate=60*len(script.split())/dur
    print('Measured words/min',round(rate,1),flush=True)
    if rate<=182:return fp,dur
    if rate>225:raise ValueError('narration too fast to repair')
    target=Path('paced.wav')
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(fp),'-af',f'atempo={169/rate:.6f}',str(target)],check=True)
    return target,validate_wav(target.read_bytes())['duration_seconds']

def alignment(fp,dur,script):
    path=Path('alignment.json')
    def check(a):
        words=[dict(start=b,end=e,text=t.strip()) for b,e,t in a if b<e]
        audit=assess(script,len(script.splitlines()),words,dur)
        print('Alignment',audit['reason'],round(audit['ratio'],4),flush=True)
        return audit['reason']=='accepted'
    old=json.loads(path.read_text())
    if fp.name!='paced.wav' and check(old):return old
    from faster_whisper import WhisperModel
    from scipy.io.wavfile import read
    from scipy.signal import resample_poly
    rate,samples=read(str(fp))
    assert rate==24000
    audio=resample_poly(samples.astype('float32')/32768,2,3)
    model=WhisperModel('medium',device='cpu',compute_type='int8',cpu_threads=4)
    for beam in (5,8):
        seg,_=model.transcribe(audio,language='pt',word_timestamps=True,beam_size=beam,condition_on_previous_text=False)
        a=[[w.start,w.end,w.word] for s in seg for w in s.words]
        if check(a):
            path.write_text(json.dumps(a,ensure_ascii=False))
            return a
    raise ValueError('new ASR still diverges')

"""Recover an exact Reel visual revision without new narration or research."""
import json,hashlib,subprocess,shutil,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from fatovia.muse_package import issue,manifest,write,sha
from fatovia.muse_visual_plan import validate
from fatovia.muse_pilot import scene_path
from fatovia.reel_captions import phrase_groups
from fatovia.muse_video import measure
from vertical import render

def stream_digest(path):
    return sha(subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-c','copy','-f','adts','-'],timeout=45))

def rework(day):
    marker=json.loads(Path('production/politizei/rework',day+'.json').read_bytes())
    if marker.get('day')!=day or marker.get('mode')!='hybrid-2d-caption-rework' or marker.get('publish_allowed') is not False:
        raise ValueError('invalid exact visual rework request')
    row,=[r for r in issue(day)['pieces'] if r['slug']==marker['slug'] and r['format']=='reel' and not r['problems']]
    source=Path('rework_input',row['slug']);video=source/'reel.mp4'
    raw=(source/'manifest.json').read_bytes();old=json.loads(raw)
    if sha(raw)!=marker['original_manifest_sha256'] or sha(video.read_bytes())!=marker['video_sha256'] or old!=manifest(row,[video]):
        raise ValueError('original material changed')
    receipt=Path('data/muse_reviews',day,row['slug']+'.json')
    prior=json.loads(receipt.read_bytes())
    if prior['manifest_sha256']!=sha(raw) or prior['decision']!='approved':
        raise ValueError('original independent factual verdict missing')
    plan=json.loads(scene_path('.',day,row['slug'],sum(r['format']=='reel' for r in issue(day)['pieces'])>1).read_bytes());validate(plan,row['script'])
    aligned,audit=json.loads((source/'captions.json').read_bytes())
    direction=json.loads((source/'direction.json').read_bytes())
    if direction['hook']!=row['opening'] or direction['word_count']!=len(aligned) or audit.get('word_coverage')!=1.0:
        raise ValueError('alignment or opening mismatch')
    groups=phrase_groups(aligned)
    out=Path('video',row['slug']);out.mkdir(parents=True,exist_ok=True)
    original_audio=stream_digest(video)
    with TemporaryDirectory() as tmp:
        pcm=Path(tmp,'voice.wav')
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(video),'-map','0:a:0','-c:a','pcm_s16le',str(pcm)],check=True)
        rendered=render(row,plan,aligned,groups,pcm,direction['duration']-.72,out)
        if rendered is None:raise ValueError('visual rework did not render')
        staged=Path(tmp,'new.mp4')
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(rendered),'-i',str(video),'-map','0:v:0','-map','1:a:0','-c','copy','-movflags','+faststart',str(staged)],check=True)
        if stream_digest(staged)!=original_audio:raise ValueError('audio changed in visual recovery')
        measure(staged)
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(staged),'-f','null','-'],check=True)
        shutil.copyfile(staged,rendered)
    shutil.copyfile(source/'captions.json',out/'captions.json')
    write(row,[rendered])
    (out/'visual_recovery.json').write_text(json.dumps({'original_manifest_sha256':sha(raw),'original_video_sha256':marker['video_sha256'],'video_sha256':sha(rendered.read_bytes()),'unchanged_audio_sha256':original_audio,'caption_timing_sha256':sha((out/'captions.json').read_bytes()),'publish_allowed':False},indent=2)+'\n')

if __name__=='__main__':rework(sys.argv[1])

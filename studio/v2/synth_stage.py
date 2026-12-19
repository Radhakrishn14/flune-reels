"""Stage 1 (needs the open-source Telugu model, run with the TTS virtualenv): text -> raw speech chunks, split at sentence ends so pauses are controllable."""
import os, re, sys, json, numpy as np, soundfile as sf
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=sys.argv[1]; MODEL=os.path.expanduser(sys.argv[2] if len(sys.argv)>2 else "~/tts")
sys.path.insert(0,HERE); from testlines import TEST
os.makedirs(OUT+"/raw",exist_ok=True); os.chdir(MODEL)
from TTS.utils.synthesizer import Synthesizer
s=Synthesizer(tts_checkpoint='te/fastpitch/best_model.pth',tts_config_path='te/fastpitch/config.json',tts_speakers_file='te/fastpitch/speakers.pth',vocoder_checkpoint='te/hifigan/best_model.pth',vocoder_config='te/hifigan/config.json')
man=[]
for i,(who,te,_) in enumerate(TEST):
    for j,part in enumerate(re.findall(r"[^.!?]+(?:\.\.\.|[.!?])?",te)):
        part=part.strip()
        if not part: continue
        w=np.array(s.tts(part,speaker_name="male"),dtype=np.float32); p=f"{OUT}/raw/{i}_{j}.wav"; sf.write(p,w,s.output_sample_rate)
        end="..." if part.endswith("...") else part[-1] if part[-1] in "!?." else "."
        man.append({"line":i,"chunk":j,"who":who,"end":end,"file":p,"text":part})
json.dump(man,open(OUT+"/manifest.json","w"),ensure_ascii=False,indent=1); print(len(man),"chunks")

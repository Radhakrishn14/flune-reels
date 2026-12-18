"""Temporary open-source voice. To swap in Google AI Studio audio, save audio/01.wav ... 08.wav and do not rerun this file."""
import os, subprocess, soundfile as sf, numpy as np
from TTS.utils.synthesizer import Synthesizer
from lines import LINES
T=os.path.expanduser('~/tts/')
os.chdir(T)
s=Synthesizer(tts_checkpoint='te/fastpitch/best_model.pth',tts_config_path='te/fastpitch/config.json',tts_speakers_file='te/fastpitch/speakers.pth',vocoder_checkpoint='te/hifigan/best_model.pth',vocoder_config='te/hifigan/config.json')
out=os.path.expanduser('~/flune/audio/')
for i,who,te,_ in LINES:
    w=np.array(s.tts(te,speaker_name="male"),dtype=np.float32)
    sf.write(out+"raw.wav",w,s.output_sample_rate)
    # one male model, two characters: Bunny is pitched up, Teja stays close to natural
    pitch,tempo={"bunny":(1.16,1.10),"teja":(0.97,1.10)}[who]
    sr=s.output_sample_rate
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",out+"raw.wav","-af",f"asetrate={int(sr*pitch)},aresample=48000,atempo={tempo/pitch:.4f},silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse","-ac","1",out+i+".wav"],check=True)
os.remove(out+"raw.wav")

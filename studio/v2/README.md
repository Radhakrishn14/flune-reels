# Studio v2: quality upgrade (test stage, awaiting owner approval)

Original Bunny and Teja drawings are untouched: `characters_v2.py` only adds optional mouth shapes, and the default drawing is pixel-identical to `../characters.py` (checked).

Pipeline (all free: open-source Telugu model, ffmpeg, numpy, scipy, pycairo):
1. `synth_stage.py OUT [MODEL_DIR]` text to raw speech, split at sentence ends (needs the AI4Bharat Telugu model, run in the TTS virtualenv).
2. `audio_v2.py OUT` per-character voices (formant-preserving pitch), noise reduction, EQ, de-esser, compression, limiter, sound effects, music, dialogue ducking, two-pass loudness mastering, and lip-sync data.
3. `render_v2.py OUT ICON.png FINAL.mp4` animated render with lip-sync, gestures, camera, effects, subtitles, colour grade, mux.

## Measured on the 13.6 s test (`samples/`)
- Loudness -14.0 LUFS integrated, true peak -1.3 dBFS, 0 clipped samples (Episode 01: -15.7 LUFS).
- Dialogue is 14.7 LU louder than the ducked music.
- 1080x1920, 30 fps, H.264 High, AAC 48 kHz stereo; full file decodes cleanly.

## Not verified (needs a human ear)
- Telugu and English pronunciation, naturalness, emotion. No free speech recognizer was reachable to test pronunciation automatically.
- Lip-sync is audio-driven (volume and spectrum), not phoneme-accurate. Its only automated check compares mouth movement with the audio envelope.
- Emotion is simulated with small pitch and tempo changes; the model has no emotion control.
- Not yet generalised to full episodes or connected to the daily workflow.

## Voice upgrade kit (added after owner feedback: local voices sound robotic)
The local open-source voice (AI4Bharat FastPitch) cannot sound human no matter how it is processed, so natural voices must come from a neural service.
- `voice_audition/GEMINI_STEPS.md`, `gemini_style.txt`, `gemini_script.txt`: audition Gemini Flash TTS (two-speaker, Telugu) in Google AI Studio and compare voice pairs on one shared conversation (`conversation.json`).
- `ingest_voice.py` + `audio_v2.py`: bring those audio files into the pipeline with NO pitch or speed changes and a light chain (no denoise, no EQ colouration). Mechanics tested with stand-in audio only; real Gemini audio has not been tested here.
- `voice_audition/indic_parler_colab.py`: UNTESTED open-source fallback (Apache-2.0, Colab).
The original local-voice path still works and is unchanged (regression-checked).

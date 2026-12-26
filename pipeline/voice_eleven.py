"""Narrator voice from ElevenLabs (used only when the user supplies their own key as a GitHub Secret).
Needs env ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID. The key is never printed or written to disk.
Usage: python -m pipeline.voice_eleven STORY.json OUTDIR -> OUTDIR/raw/NN.wav"""
import json, os, subprocess, sys, urllib.request
def main(story, out):
    key, vid = os.environ["ELEVENLABS_API_KEY"], os.environ["ELEVENLABS_VOICE_ID"]; st = json.load(open(story, encoding="utf-8")); os.makedirs(out + "/raw", exist_ok=True)
    for i, l in enumerate(st["lines"], 1):
        body = json.dumps({"text": l["telugu"], "model_id": "eleven_multilingual_v2", "voice_settings": {"stability": .4, "similarity_boost": .8, "style": .35, "use_speaker_boost": True}}).encode()
        rq = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128", body, {"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
        try: mp3 = urllib.request.urlopen(rq, timeout=120).read()
        except urllib.error.HTTPError as e: sys.exit(f"ElevenLabs error {e.code} on line {i}: {e.read()[:200].decode('utf-8', 'replace')}")
        open(f"{out}/raw/{i:02d}.mp3", "wb").write(mp3)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{out}/raw/{i:02d}.mp3", "-ar", "24000", "-ac", "1", f"{out}/raw/{i:02d}.wav"], check=True); os.remove(f"{out}/raw/{i:02d}.mp3")
    print("elevenlabs lines:", len(st["lines"]))
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])

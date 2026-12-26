"""Build one episode end to end: voices -> mix -> animation -> QC.
Usage: python -m pipeline.make_episode STORY.json OUTDIR [--standin]
  default: real voices from Gemini TTS (needs GEMINI_API_KEY)   --standin: placeholder audio for mechanics tests only."""
import glob, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PY = sys.executable
def run(*a, **kw):
    print("+", " ".join(str(x) for x in a)[:160], flush=True); subprocess.run([str(x) for x in a], check=True, **kw)
def main():
    story = os.path.abspath(sys.argv[1]); out = os.path.abspath(sys.argv[2]); standin = "--standin" in sys.argv; os.makedirs(out, exist_ok=True)
    run(PY, "-m", "pipeline.validate_story", story, cwd=ROOT) if False else run(PY, ROOT + "/pipeline/validate_story.py", story)
    sys.path.insert(0, ROOT); from pipeline import story_tools
    resolved = out + "/story.json"; json.dump(story_tools.resolve(json.load(open(story, encoding="utf-8"))), open(resolved, "w", encoding="utf-8"), ensure_ascii=False, indent=1); story = resolved
    voice = "standin" if standin else (sys.argv[sys.argv.index("--voice") + 1] if "--voice" in sys.argv else "svara")
    if voice == "standin": run(PY, "-m", "pipeline.standin_audio", story, out, cwd=ROOT)
    elif voice == "gemini": run(PY, "-m", "pipeline.gemini_tts", story, out, cwd=ROOT)
    elif os.environ.get("FLUNE_VOICE") == "eleven": run(PY, "-m", "pipeline.voice_eleven", story, out, cwd=ROOT)
    else: run(PY, "-m", "pipeline.voice_svara", story, out, cwd=ROOT)
    st = json.load(open(story, encoding="utf-8")); files = sorted(glob.glob(out + "/raw/*.wav")); assert len(files) == len(st["lines"]), "audio/line count mismatch"
    man = [{"line": i, "chunk": 0, "who": l["speaker"], "end": ".", "file": f, "text": l["telugu"], "supplied": True} for i, (l, f) in enumerate(zip(st["lines"], files))]
    json.dump(man, open(out + "/manifest.json", "w"), ensure_ascii=False, indent=1)
    env = dict(os.environ, FLUNE_STORY=story)
    run(PY, ROOT + "/studio/v2/audio_v2.py", out, env=env)
    run(PY, ROOT + ("/studio/v4/render_news.py" if "news" in st else "/studio/v3/render_v3.py"), out, ROOT + "/assets/flune_icon.png", out + "/episode.mp4", env=env)
    run(PY, ROOT + "/pipeline/qc_episode.py", out + "/episode.mp4", out, env=env)
if __name__ == "__main__": main()

# Voice shootout
Same four lines, three services, no pitch/speed processing, no placeholder audio. Run the **Voice Shootout** workflow (Actions tab, manual), then download the `shootout-*` artifacts.
Each `pair_X` folder has `bunny_all`, `teja_all` and `conversation_all` as WAV + MP3, plus the four individual line files and `report.json` (duration, loudness, median pitch per file).
Secrets needed (GitHub Settings > Secrets > Actions): `GEMINI_API_KEY`, `SARVAM_API_KEY`. Indic Parler is a *gated* Hugging Face model: sign in to Hugging Face (free), open https://huggingface.co/ai4bharat/indic-parler-tts and accept its access terms, create a read-only token and add it as secret `HF_TOKEN`. A service with a missing key is reported NOT TESTED.
Voice genders for Sarvam and Parler's Kiran are not stated in their docs: listen and judge.

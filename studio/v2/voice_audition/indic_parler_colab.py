"""UNTESTED fallback: AI4Bharat Indic Parler-TTS (Apache-2.0, free to run, Telugu supported). Run it in a free Colab GPU notebook: pip install git+https://github.com/huggingface/parler-tts.git transformers
Caveat: Telugu has only one clearly male speaker (Prakash), so Bunny and Teja would differ mainly by description."""
import json, torch, soundfile as sf
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer
dev = "cuda" if torch.cuda.is_available() else "cpu"
m = ParlerTTSForConditionalGeneration.from_pretrained("ai4bharat/indic-parler-tts").to(dev)
tok = AutoTokenizer.from_pretrained("ai4bharat/indic-parler-tts"); dtok = AutoTokenizer.from_pretrained(m.config.text_encoder._name_or_path)
DESC = {"bunny": "Prakash speaks in a happy, expressive and animated young male voice with a fast pace, very clear audio, no background noise.",
        "teja": "Prakash speaks in a calm, warm, confident male voice with a moderate pace, conversational, very clear audio, no background noise."}
for i, l in enumerate(json.load(open("conversation.json", encoding="utf-8")), 1):
    d = dtok(DESC[l["who"]], return_tensors="pt").to(dev); p = tok(l["telugu"], return_tensors="pt").to(dev)
    out = m.generate(input_ids=d.input_ids, attention_mask=d.attention_mask, prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
    sf.write(f"{i:02d}.wav", out.cpu().numpy().squeeze(), m.config.sampling_rate)

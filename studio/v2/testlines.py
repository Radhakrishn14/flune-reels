# Quality-test dialogue. Telugu script (English tech words spelled in Telugu for better TTS pronunciation) plus Tenglish subtitles.
TEST=[
("bunny","అరేయ్ తేజా! రేపే ఎగ్జామ్ రా... టెన్షన్ గా ఉంది!","Arey Teja! Repe exam raa... tension ga undi!"),
("teja","ఆగు! ఒక ఫ్రీ ఏఐ టూల్ ఉంది. నీ నోట్స్ ని పాడ్కాస్ట్ చేస్తుంది!","Aagu! Oka free AI tool undi. Nee notes ni podcast chesthundi!"),
("bunny","వావ్! తెలుగులో కూడానా?","Wow! Telugu lo koodaa?"),
("teja","అవును రా! జెమిని నోట్బుక్ ట్రై చెయ్!","Avunu raa! Gemini Notebook try chey!"),
]

import os as _os, json as _json
if _os.environ.get("FLUNE_CONVERSATION"):   # use a different conversation (e.g. voice_audition/conversation.json)
    TEST = [(l["who"], l["telugu"], l["tenglish"]) for l in _json.load(open(_os.environ["FLUNE_CONVERSATION"], encoding="utf-8"))]

"""Where things live. AUDIO_WORK holds downloads, caches and stems and is never committed."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
TOOLS = REPO / 'tools' / 'audio'
PUBLIC = REPO / 'public' / 'audio'
WORK = Path(os.environ.get('AUDIO_WORK', Path.home() / '.cache' / 'london-audio'))
SRC = WORK / 'src'
TTS = WORK / 'tts'
CACHE = WORK / 'cache'
OUT = WORK / 'out'      # mastered 44.1 kHz wavs before encoding
PNG = WORK / 'png'
for d in (CACHE, OUT, PNG):
    d.mkdir(parents=True, exist_ok=True)
SR = 44100

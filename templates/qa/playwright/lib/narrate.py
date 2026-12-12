"""Speaks narration lines for QA videos in a cloned voice, with Chatterbox, on this machine (QA_AUDIO=voice).

  <chatterbox python> narrate.py <jobs.json> <voice sample .wav>

jobs.json is a list of {"text": ..., "out": ...}. The model loads once, then each line is written to its out path
(through a temporary file, so a stopped run never leaves half a clip in the cache). lib/videoCuts.ts runs this only
for lines its cache doesn't have yet, so wording heard once is never spoken again.
"""
import json
import os
import sys
from pathlib import Path

import torch
import torchaudio as ta
from chatterbox.tts import ChatterboxTTS

jobs = json.loads(Path(sys.argv[1]).read_text())
sample = sys.argv[2]
device = "mps" if torch.backends.mps.is_available() else "cpu"
model = ChatterboxTTS.from_pretrained(device=device)
for job in jobs:
    out = Path(job["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    wav = model.generate(job["text"], audio_prompt_path=sample, exaggeration=0.5, cfg_weight=0.5)
    tmp = out.with_suffix(".tmp.wav")
    ta.save(str(tmp), wav, model.sr)
    os.replace(tmp, out)
    print(f"{round(wav.shape[-1] / model.sr, 1)} s: {job['text']}", flush=True)

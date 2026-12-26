"""Wort-Zeitstempel als Grundlage fuer die Timeline.
Aufruf: python transkribieren.py <video> [sprache=de]
Benoetigt: pip install faster-whisper, ffmpeg. Das Sprachmodell wird beim ersten Mal geladen.
"""
import subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"])
audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
model = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cpu", compute_type="int8")
segs, _ = model.transcribe(audio, language=sys.argv[2] if len(sys.argv) > 2 else "de", word_timestamps=True)
sys.stdout.reconfigure(encoding="utf-8")
print("start_s  ende_s  frame30  wort")
for s in segs:
    for w in s.words:
        print(f"{w.start:7.2f} {w.end:7.2f} {round(w.start * 30):8d}  {w.word.strip()}")

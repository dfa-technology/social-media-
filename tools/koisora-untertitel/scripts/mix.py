"""Mischt Musik unter die Stimme: beim Sprechen leiser (nach Zeitstempeln), in Pausen lauter.
Aufruf: python mix.py <timeline.py> <originalvideo> <video_mit_untertiteln> <musik.wav> <ausgabe.mp4>
Die Stimme kommt aus dem Originalvideo. Benoetigt numpy, scipy, ffmpeg.
"""
import os, runpy, subprocess, sys
import numpy as np
from scipy.io import wavfile

BASE_DB = 3.0        # Musikpegel in Sprechpausen
DUCK_DB = -9.0       # zusätzliche Absenkung während gesprochen wird
ATTACK, RELEASE = 0.12, 0.35   # s: vor dem Wort runter, nach dem Wort wieder hoch

tl, ORIG, video, music, out = sys.argv[1:6]
cfg = runpy.run_path(tl)
DUR, CUT, SPEECH, PEAK_KEEP = cfg["DUR"], cfg["CUT"], cfg["SPEECH"], cfg["PEAK_KEEP"]
sr, m = wavfile.read(music)
m = m.astype(np.float32) / 32768.0
n = int(DUR * sr)
m = m[:n]
t = np.arange(n) / sr

duck = np.zeros(n, np.float32)
for a, b in SPEECH:
    lo, hi = a - ATTACK, b + RELEASE
    ramp_in = np.clip((t - lo) / ATTACK, 0, 1)
    ramp_out = np.clip((hi - t) / RELEASE, 0, 1)
    duck = np.maximum(duck, np.minimum(ramp_in, ramp_out))
duck = 0.5 - 0.5 * np.cos(np.pi * duck)               # weiche S-Kurve
gain_db = BASE_DB + DUCK_DB * duck
for a, b, maxcut in PEAK_KEEP:
    sel = (t >= a) & (t < b)
    gain_db[sel] = np.maximum(gain_db[sel], BASE_DB - maxcut)
fade = np.clip((DUR - t) / 0.2, 0, 1)                   # kurzes Ausblenden am Videoende
m *= (10 ** (gain_db / 20) * fade)[:, None]

# ---------------- Auflade-Whoosh vor dem Schnitt (nicht geduckt) ----------------
rng = np.random.default_rng(3)


def whoosh(length=0.9):
    """Rauschen, das sich öffnet und anschwillt und genau auf dem Schnitt endet."""
    k = int(length * sr)
    x = rng.standard_normal(k).astype(np.float32)
    u = np.linspace(0, 1, k)
    # zeitvariabler Tiefpass (einpoliger Filter, Cutoff 300 Hz -> 9 kHz)
    fc = 300 * (30 ** (u ** 2))
    a = np.exp(-2 * np.pi * fc / sr)
    y = np.zeros(k, np.float32)
    acc = 0.0
    for i in range(k):
        acc = a[i] * acc + (1 - a[i]) * x[i]
        y[i] = acc
    env = u ** 2.5 * (1 - np.clip((u - 0.97) / 0.03, 0, 1))
    y = y * env
    return y / (np.abs(y).max() + 1e-9) * 0.35


def add(sig, start, gain_db):
    i0 = int(start * sr)
    seg = sig[: max(0, min(len(sig), n - i0))] * 10 ** (gain_db / 20)
    m[i0:i0 + len(seg)] += seg[:, None]


wh = whoosh()
add(wh, CUT - len(wh) / sr, -14.0)   # leiser Auflade-Whoosh, endet auf dem Schnitt (kein Boom)
tmp = os.path.splitext(out)[0] + "_musik_geduckt.wav"
wavfile.write(tmp, sr, (np.clip(m, -1, 1) * 32767).astype(np.int16))

subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", ORIG, "-i", tmp, "-filter_complex",
                "[1:a]highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[v];"
                "[v][2:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.84:level=false[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", str(DUR), out], check=True)
os.remove(tmp)
print("ok", out)

"""Lay the cleaned 4-bar loop under the AusZeit video, locked to the cut.
Downbeat with the strong kick on the Enter press (5.19 s). Filtered intro, dip while typing,
full from Enter, filter + fade under the DFA card. Output mono npy for audio.py.
Usage: python3 arrange_tt.py loop.wav out.npy [dur]"""
import sys, wave, numpy as np
from scipy.signal import butter, sosfilt
w = wave.open(sys.argv[1]); SR = w.getframerate()
lp_ = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float).mean(1) / 32768
DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 28.6; N = int(DUR * SR)
BEAT = 60 / 114.08; LOOP = len(lp_)
ENTER = 5.19; OFF = 4 * BEAT                       # loop starts at track beat 6, beat 10 = drop bar
t = np.arange(N) / SR
idx = (np.round((t - ENTER + OFF) * SR).astype(int)) % LOOP
music = lp_[idx]
# smooth the loop seam (wrap point) with a tiny crossfade window
seam = np.where(np.abs(((t - ENTER + OFF) * SR) % LOOP) < 1)[0]
def filt(x, f): return sosfilt(butter(2, f, 'lowpass', fs=SR, output='sos'), x)
dark = filt(music, 380)
def ramp(a, b): return np.clip((t - a) / (b - a), 0, 1)
# wet = 1 -> full music, 0 -> lowpassed
wet = ramp(0.2, 1.5)                                          # intro opens up to the first transition (beat at 1.51 s)
wet = wet * (1 - .85 * ramp(3.55, 3.75) * (1 - ramp(ENTER - .02, ENTER)))   # dip while typing, back on Enter
wet = wet * (1 - ramp(25.4, 26.6))                            # closes under the DFA card
vol = np.ones(N)
vol *= .55 + .45 * ramp(0, 1.5)
vol *= 1 - .3 * ramp(3.55, 3.75) * (1 - ramp(ENTER - .02, ENTER))
fo = ramp(26.0, DUR); vol *= (1 - fo) ** 1.6
fi = int(.25 * SR); vol[:fi] *= np.linspace(0, 1, fi)
out = (dark * (1 - wet) + music * wet) * vol
out /= np.abs(out).max() + 1e-9
np.save(sys.argv[2], out.astype(np.float32))
beats = [ENTER + k * BEAT for k in range(-10, 45)]
for ev, name in [(1.5, 'transition 1'), (5.19, 'Enter'), (7.72, 'to plates'), (8.85, 'plates land'), (9.5, 'plates whoosh'),
                 (11.1, 'image wall'), (12.4, 'to phone'), (17.42, 'click'), (18.0, 'ding'), (19.12, 'to reviews'), (20.5, 'review 1'),
                 (22.35, 'end logo'), (25.95, 'DFA logo')]:
    d = min(beats, key=lambda b: abs(b - ev)) - ev
    print(f'{name:14s} {ev:6.2f}s  nearest beat {d*1000:+5.0f} ms')

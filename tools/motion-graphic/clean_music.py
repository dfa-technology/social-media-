"""Remove one-off sound effects from the TikTok track by repetition (REPET):
the 4 main bars are compared at the same bar position; whatever is not present in most bars
(typing, whooshes, clicks) is masked out. Output: one clean 4-bar loop (stereo wav)
plus the residual (what was removed) for checking.
Usage: python3 clean_music.py in48k_stereo.wav loop.wav removed.wav"""
import sys, wave, numpy as np
from scipy.signal import stft, istft

w = wave.open(sys.argv[1]); SR = w.getframerate()
x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float) / 32768
BPM = 114.08; BEAT = 60 / BPM; PH = 0.010
BAR = 4 * BEAT
starts = [PH + k * BEAT for k in (6, 10, 14, 18)]      # 4 bars, beat 6..22 (3.17 s .. 11.58 s)
L = int(round(BAR * SR)); PAD = int(.05 * SR); NFFT = 2048; HOP = 256

segs = []
for s in starts:
    i0 = int(round(s * SR)); segs.append(x[i0 - PAD:i0 + L + PAD])
specs = [[stft(sg[:, c], SR, nperseg=NFFT, noverlap=NFFT - HOP)[2] for c in (0, 1)] for sg in segs]
mono = np.array([np.abs(sp[0]) + np.abs(sp[1]) for sp in specs]) / 2          # (bars, f, t)
# allow tiny timing jitter: model = median across bars of a 3-frame max-smoothed magnitude
model = np.median(mono, axis=0)
out_bars = []; res_bars = []
for b, sp in enumerate(specs):
    m = np.clip(model / (mono[b] + 1e-9), 0, 1) ** 1.5                         # soft mask, stricter on outliers
    fr = np.fft.rfftfreq(NFFT, 1 / SR)[:, None]
    m = np.where(fr < 300, 1.0, np.where(fr < 450, m ** ((fr - 300) / 150), m))     # keep bass + kick untouched
    ys = []; rs = []
    for c in (0, 1):
        y = istft(sp[c] * m, SR, nperseg=NFFT, noverlap=NFFT - HOP)[1][:len(segs[b])]
        ys.append(y); rs.append(segs[b][:, c] - y)
    out_bars.append(np.stack(ys, 1)); res_bars.append(np.stack(rs, 1))

# stitch the 4 bars with short equal-power crossfades at the bar lines
def stitch(bars):
    out = np.zeros((4 * L + 2 * PAD, 2)); fade = np.linspace(0, np.pi / 2, 2 * PAD)
    for b, y in enumerate(bars):
        y = y.copy()
        if b > 0: y[:2 * PAD] *= np.sin(fade)[:, None] ** 2
        if b < 3: y[-2 * PAD:] *= np.cos(fade)[:, None] ** 2
        out[b * L:b * L + len(y)] += y
    return out[PAD:PAD + 4 * L]
loop = stitch(out_bars); res = stitch(res_bars)
def save(p, a):
    a = np.clip(a, -1, 1)
    with wave.open(p, 'wb') as o:
        o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((a * 32767).astype(np.int16).tobytes())
save(sys.argv[2], loop); save(sys.argv[3], res)
print('loop', len(loop) / SR, 's  removed energy %.1f%%' % (100 * (res ** 2).sum() / ((loop + res) ** 2).sum()))

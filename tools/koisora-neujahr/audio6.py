# Sound v4: realistische mechanische Tastatur (Anschlag + Loslassen, Modal-Synthese, Raum), Ticks, Pling, Whoosh, Glocke
import json, numpy as np, sys
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; DUR = float(sys.argv[1]); rng = np.random.default_rng(7)
out = np.zeros(int(DUR * SR) + SR)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def modes(freqs, decays, amps, n):
    t = np.arange(n) / SR; y = np.zeros(n)
    for f, d, a in zip(freqs, decays, amps):
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / d)
    return y
def key_sound(v=1.0, space=False):
    n = int(0.16 * SR); y = np.zeros(n)
    # 1) Klick der Feder/Kappe: kurzer heller Impuls
    nc = int(0.004 * SR); click = rng.standard_normal(nc) * np.exp(-np.arange(nc) / (0.0007 * SR))
    click = bp(click, 2500, 9000); y[:nc] += 0.55 * click / (np.abs(click).max() + 1e-9)
    # 2) Bottom-out: Kappe trifft Platte -> Resonanzen der Kappe (1.2-4 kHz) und des Gehaeuses (300-700 Hz)
    o = int(0.0025 * SR); m = n - o
    fc = rng.uniform(1300, 1900) * (0.8 if space else 1)
    cap = modes([fc, fc * 1.63, fc * 2.41, fc * 3.1], [0.006, 0.004, 0.003, 0.002], [1, .6, .4, .25], m)
    case = modes([rng.uniform(320, 420) * (0.75 if space else 1), rng.uniform(560, 700)], [0.018, 0.010], [0.9, 0.45], m)
    exc = np.zeros(m); exc[:int(0.001 * SR)] = 1
    y[o:] += 0.75 * cap + 0.85 * case
    nn = int(0.012 * SR); noise = bp(rng.standard_normal(nn), 900, 6000) * np.exp(-np.arange(nn) / (0.0025 * SR))
    y[o:o + nn] += 0.35 * noise / (np.abs(noise).max() + 1e-9)
    # 3) Loslassen ~70-95 ms spaeter, leiser und heller
    r = int(rng.uniform(0.07, 0.095) * SR); mr = n - r
    rel = modes([fc * 1.2, fc * 2.0, rng.uniform(450, 600)], [0.003, 0.002, 0.007], [.5, .3, .35], mr)
    y[r:] += 0.28 * rel
    y = hp(y, 140); y = lp(y, 11000)
    return v * y / (np.abs(y).max() + 1e-9)
def add(x, t, g):
    i = int(t * SR); out[i:i + len(x)] += g * x[:len(out) - i]
# kleiner Raum fuer die Tastatur
ir_n = int(0.12 * SR); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / (0.025 * SR)); ir = lp(ir, 5000); ir[0] = 0
keys = np.zeros_like(out)
ev = json.load(open('v4/clicks.json'))
from scipy.io import wavfile as _w
KS=[(_w.read(f'v5/keys/key_{i:02d}.wav')[1].mean(1)) for i in range(11)]
for t, kind in ev:
    if kind == 'key':
        kc = globals().setdefault('kc', 0); globals()['kc'] += 1; x = KS[(kc * 7) % 11] * (0.8 + 0.2 * ((kc * 5) % 3) / 2); i = int(t * SR); keys[i:i + len(x)] += x[:len(keys) - i]
pass
out += 0.55 * keys
def tick():
    n = int(0.05 * SR); t = np.arange(n) / SR
    return hp(modes([3200, 5100], [0.004, 0.002], [1, .4], n), 800)
for t, kind in ev:
    if kind == 'tick': add(tick(), t, 0.22)
def tone(fs, d, dec, n_s):
    n = int(n_s * SR); t = np.arange(n) / SR; y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / dec * (1 + k * .6)) for k, (f, a) in enumerate(fs))
    att = np.minimum(1, t / 0.004); return y * att
pl = [x for x in ev if x[1] == 'pling'][0][0]
add(tone([(1318.5, 1), (2637, .35), (3956, .12)], 0, 0.35, 1.2), pl, 0.20)
add(tone([(1760, 1), (3520, .3)], 0, 0.3, 1.0), pl + 0.09, 0.13)
OUT0 = float(sys.argv[2])
n = int(0.9 * SR); t = np.arange(n) / SR; env = np.sin(np.pi * np.minimum(t / 0.9, 1)) ** 2
w = rng.standard_normal(n); w = np.concatenate([bp(w[i:i + 2400], 300 + 2500 * (i / n), 900 + 4000 * (i / n)) for i in range(0, n, 2400)])[:n] * env
add(w / np.abs(w).max(), OUT0 + 0.12, 0.28)
add(tone([(880, 1), (1318.5, .5), (2200, .2), (2637, .15)], 0, 0.9, 2.5), OUT0 + 0.72, 0.13)

# v6: Uebergangs-Sounds (jeder Typ nur einmal)
def sweep(dur, f0, f1, bw, seed):
    r = np.random.default_rng(seed); n = int(dur * SR); z = r.standard_normal(n); y = np.zeros(n); blk = 1200
    for i in range(0, n, blk):
        q = i / n; fc = f0 * (f1 / f0) ** q; y[i:i + blk] = bp(z[max(0, i - 600):i + blk], fc / bw, min(fc * bw, 15000))[-len(y[i:i + blk]):]
    t = np.arange(n) / n; return y * np.sin(np.pi * t) ** 2 / (np.abs(y).max() + 1e-9)
add(sweep(0.55, 250, 2200, 1.6, 11), 3.46, 0.20)   # Zoom: aufsteigender, luftiger Rise
x = sweep(0.32, 3500, 700, 1.5, 12); x = lp(x, 7000); add(x / np.abs(x).max(), 8.02, 0.24)   # Whip: kurzer Swish
wavfile.write("v6/sfx.wav", SR, out[:int(DUR * SR)].astype(np.float32))
print('sfx ok')

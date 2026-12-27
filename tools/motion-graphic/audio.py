import numpy as np, wave, sys
SR = 48000; DUR = 23.0; N = int(SR * DUR)
rng = np.random.default_rng(7)
t = np.arange(N) / SR

def lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y

def env_adsr(n, a, d, s, r):
    e = np.ones(n) * s; A = int(a * SR); D = int(d * SR); R = int(r * SR)
    e[:A] = np.linspace(0, 1, A); e[A:A + D] = np.linspace(1, s, D); e[-R:] *= np.linspace(1, 0, R)
    return e

def note(f, dur, vel=1.0):
    n = int(dur * SR); tt = np.arange(n) / SR
    # soft e-piano: sine + bell-ish 2nd partial decaying fast
    x = np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 3) + 0.08 * np.sin(2 * np.pi * 3.01 * f * tt) * np.exp(-tt * 6)
    x *= np.exp(-tt * 0.6) * env_adsr(n, 0.02, 0.4, 0.7, 0.6)
    return x * vel

def mf(m): return 440 * 2 ** ((m - 69) / 12)

music = np.zeros(N)
bpm = 84; bar = 4 * 60 / bpm
chords = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 55, 59, 64], [55, 59, 62, 64]]  # Am7 Fmaj7 Cmaj7 G6
bass = [45, 41, 36, 43]
k = 0; pos = 0.0
while pos < DUR:
    ch = chords[k % 4]; i0 = int(pos * SR)
    for j, m in enumerate(ch):
        nn = note(mf(m), bar + 0.8, 0.16); st = i0 + int(j * 0.018 * SR)
        e = min(N, st + len(nn)); music[st:e] += nn[:e - st]
    # gentle off-beat re-strike
    for beat in (2,):
        st = i0 + int(beat * 60 / bpm * SR)
        for m in ch[1:]:
            nn = note(mf(m + 12), 1.2, 0.04); e = min(N, st + len(nn)); music[st:e] += nn[:e - st]
    bn = note(mf(bass[k % 4]), bar, 0.5); bn = np.sin(np.cumsum(np.full(len(bn), 2 * np.pi * mf(bass[k % 4]) / SR))) * env_adsr(len(bn), 0.03, 0.5, 0.6, 0.5) * 0.35
    e = min(N, i0 + len(bn)); music[i0:e] += bn[:e - i0]
    pos += bar; k += 1
# shaker on 8ths
for b in np.arange(0, DUR, 30 / bpm):
    i0 = int(b * SR); n = int(0.06 * SR)
    if i0 + n < N: music[i0:i0 + n] += rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 60) * 0.015
music = lp(music, 3200)
fade = np.ones(N); fi = int(0.4 * SR); fo = int(2.0 * SR)
fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
music *= fade

# ---------------- SFX ----------------
sfx = np.zeros(N)
def add(x, at, g=1.0):
    i0 = int(at * SR); e = min(N, i0 + len(x)); sfx[i0:e] += x[:e - i0] * g

def whoosh(dur=0.6, f0=300, f1=2500, peak=0.55):
    n = int(dur * SR); tt = np.linspace(0, 1, n)
    nz = rng.normal(0, 1, n)
    fc = f0 + (f1 - f0) * np.sin(np.pi * tt) ** 2
    # time-varying one-pole lowpass + highpass-ish by subtracting slower lp
    y = np.empty(n); s = 0.0; s2 = 0.0
    for i in range(n):
        a = np.exp(-2 * np.pi * fc[i] / SR); s = (1 - a) * nz[i] + a * s
        a2 = np.exp(-2 * np.pi * 120 / SR); s2 = (1 - a2) * s + a2 * s2
        y[i] = s - s2
    env = np.where(tt < peak, (tt / peak) ** 2, ((1 - tt) / (1 - peak)) ** 1.5)
    return y * env * 2.2

def riser(dur=0.8):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 200 + 1400 * (tt / dur) ** 2
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.15 + whoosh(dur, 400, 6000, 0.95) * 0.6
    return x * (tt / dur) ** 1.5

def click():
    n = int(0.05 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1800 * tt) * 0.5 + rng.normal(0, 1, n) * 0.3) * np.exp(-tt * 140)

def chime(base=880):
    n = int(1.4 * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f, a, d in [(base, 1, 3), (base * 1.5, .6, 4), (base * 2, .35, 5), (base * 3, .15, 7)]:
        x += a * np.sin(2 * np.pi * f * tt) * np.exp(-tt * d)
    return x * 0.22 * np.minimum(1, tt / 0.004)

def pop():
    n = int(0.12 * SR); tt = np.arange(n) / SR
    f = 900 - 500 * tt / 0.12
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 40) * 0.35

def swell(dur=1.4):
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for m in [57, 64, 69, 72]:
        x += np.sin(2 * np.pi * mf(m) * tt)
    env = np.sin(np.pi * np.minimum(1, tt / dur)) ** 2
    return lp(x * env * 0.06, 2500)

def hit():
    n = int(1.2 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * (55 + 40 * np.exp(-tt * 20)) * tt) * np.exp(-tt * 3.5) * 0.5

def tick():
    n = int(0.03 * SR); tt = np.arange(n) / SR
    return rng.normal(0, 1, n) * np.exp(-tt * 200) * 0.12

add(swell(1.6), 0.0, 1.0); add(whoosh(0.9, 200, 1800, .8), 0.05, .35)
add(chime(1318), 0.88, .45)
add(whoosh(0.7, 300, 3000, .55), 1.5, .8)
add(whoosh(0.6, 300, 2800, .55), 2.4, .7)
add(whoosh(0.45, 400, 2400, .4), 3.35, .45)
add(pop(), 4.42, .8); add(pop(), 4.55, .5)
add(whoosh(1.1, 200, 2600, .55), 5.0, .9)
add(whoosh(0.4, 300, 2000, .4), 6.0, .4)
add(swell(1.6), 6.7, 1.0); add(whoosh(1.2, 150, 1500, .6), 6.75, .5)
add(riser(0.75), 7.9, .9); add(whoosh(0.5, 400, 4000, .3), 8.6, .7)
add(whoosh(0.6, 200, 1600, .3), 8.8, .5)
add(riser(0.85), 10.5, .9)
add(click(), 11.63, 1.0)
add(whoosh(0.4, 600, 3000, .5), 11.8, .35)
add(chime(1046), 12.23, .8)
add(pop(), 12.47, .6)
add(whoosh(0.45, 400, 2500, .4), 13.42, .55)
add(whoosh(0.7, 200, 1800, .3), 13.85, .55)
for tt_ in [14.6, 15.0, 15.38, 15.74]: add(whoosh(0.3, 800, 4000, .5), tt_, .35); add(tick(), tt_ + 0.17, .8)
add(whoosh(0.45, 400, 2500, .4), 16.12, .55)
add(whoosh(0.7, 200, 1800, .3), 17.1, .5)
for tt_ in [17.55, 17.95, 18.35]: add(chime(1568) * 0.25, tt_, .6)
add(whoosh(0.6, 300, 3200, .6), 19.0, .7)
add(hit(), 19.42, .7); add(swell(2.0), 19.35, 1.2)
add(chime(1318), 20.07, .4)
add(chime(659) * 0.6, 20.6, .4)

mix = music * 1.5 + sfx * 0.7
# stereo: slight width via delayed copy
L = mix; R = np.concatenate([np.zeros(12), mix[:-12]])
st = np.stack([L, R], 1); st /= max(1e-9, np.abs(st).max()) / 0.9
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok')

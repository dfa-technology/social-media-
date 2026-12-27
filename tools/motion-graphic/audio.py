import numpy as np, wave, sys
SR = 48000; DUR = 28.6; N = int(SR * DUR)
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
        e = min(N, st + len(nn))
        if e > st: music[st:e] += nn[:e - st]
    # gentle off-beat re-strike
    for beat in (2,):
        st = i0 + int(beat * 60 / bpm * SR)
        for m in ch[1:]:
            nn = note(mf(m + 12), 1.2, 0.04); e = min(N, st + len(nn))
            if e > st: music[st:e] += nn[:e - st]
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

# ---------------- SFX (samples from the attached "Just Sfx" video) ----------------
sfx = np.zeros(N)
D="/tmp/claude-0/s/367365911066/scratchpad/sfx/"
def load(n):
    w=wave.open(D+n+".wav"); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,w.getnchannels()).astype(float).mean(1)/32768
    return x/(np.abs(x).max()+1e-9)*0.9
S={n:load(n) for n in ["enter","thump","tick","tick2","air","cinematic","pop","whoosh","swish","pop_lo","ui","shimmer"]+[f"key_{i:02d}" for i in range(11)]}
def add(n, at, g=1.0):
    x=S[n]; i0=int(at*SR); e=min(N,i0+len(x)); sfx[i0:e]+=x[:e-i0]*g
KEYS=[3.98+i*0.05+(0.04 if i>6 else 0)+(0.04 if i>18 else 0) for i in range(22)]
# v5: premium-minimal like the reference. Only highlights, every sound type used once
# (exceptions the client asked to keep: typing and the review ticks).
def soft(x, cut, tail=0.12):
    y = lp(x, cut); n = min(len(y), int(tail*SR)); y[-n:] *= np.linspace(1, 0, n); return y
# 1 logo appears: soft shimmer
x = soft(S["shimmer"], 6000, .25); i0 = int(0.12*SR); sfx[i0:i0+len(x)] += x*.22
# 2 search bar: typing + enter (unchanged from v3)
for i,t in enumerate(KEYS): add(f"key_{(i*7)%11:02d}",t,.32+0.08*((i*5)%3)/2)
add("enter",5.19,.8)
# 2b plates: soft landing pop, then a gentle filtered air sweep while the row slides
x = soft(S["pop_lo"], 2500, .05); i0 = int(8.85*SR); sfx[i0:i0+len(x)] += x*.22
x = load("whoosh_short"); x = soft(x, 9000, .2); i0 = int(9.5*SR); sfx[i0:i0+len(x)] += x*.36
# 3 image wall flies in: the only swish of the video
x = soft(S["swish"], 5000, .15); i0 = int(11.1*SR); sfx[i0:i0+len(x)] += x*.35
# 4 reserve button: click, then confirmation on the checkmark
add("key_04",17.42,.3)
x = soft(S["ui"], 4000, .12); i0 = int(18.02*SR); sfx[i0:i0+len(x)] += x*.28
# 5 reviews light up (unchanged from v3)
for t in [20.5,20.9,21.3]: add("tick2",t,.4)
# 6 end logo: soft low thump
x = soft(S["thump"], 2500, .15); i0 = int(22.35*SR); sfx[i0:i0+len(x)] += x*.33
# 7 DFA sign-off: one very quiet tick
x = soft(S["tick"], 3500, .08); i0 = int(25.95*SR); sfx[i0:i0+len(x)] += x*.18


mix = music * 0.38 + sfx * 1.0
# stereo: slight width via delayed copy
L = mix; R = np.concatenate([np.zeros(12), mix[:-12]])
st = np.stack([L, R], 1); st /= max(1e-9, np.abs(st).max()) / 0.9
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok')

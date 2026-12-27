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

music = np.load("music_tt.npy").astype(float)[:N]
music = np.pad(music, (0, N - len(music)))

# beat sync: SFX times are written on the old timeline and mapped like the video
WARP=[(0,0),(1.5,1.508),(5.19,5.19),(7.72,7.820),(8.85,8.872),(9.5,9.398),(11.1,10.976),(12.4,12.554),(17.42,17.287),(18.0,17.813),(19.12,18.865),(20.5,20.443),(20.9,20.969),(21.3,21.495),(22.35,22.547),(23.55,23.598),(25.95,26.227),(28.6,28.6)]
def M(t):
    for (a0,b0),(a1,b1) in zip(WARP,WARP[1:]):
        if t<=a1: return b0+(t-a0)*(b1-b0)/(a1-a0)
    return t
# ---------------- SFX (samples from the attached "Just Sfx" video) ----------------
sfx = np.zeros(N)
D="/tmp/claude-0/s/367365911066/scratchpad/sfx/"
def load(n):
    w=wave.open(D+n+".wav"); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,w.getnchannels()).astype(float).mean(1)/32768
    return x/(np.abs(x).max()+1e-9)*0.9
S={n:load(n) for n in ["enter","thump","tick","tick2","air","cinematic","pop","whoosh","swish","pop_lo","ui","shimmer"]+[f"key_{i:02d}" for i in range(11)]}
def add(n, at, g=1.0):
    x=S[n]; i0=int(M(at)*SR); e=min(N,i0+len(x)); sfx[i0:e]+=x[:e-i0]*g
KEYS=[3.98+i*0.05+(0.04 if i>6 else 0)+(0.04 if i>18 else 0) for i in range(22)]
# v5: premium-minimal like the reference. Only highlights, every sound type used once
# (exceptions the client asked to keep: typing and the review ticks).
def soft(x, cut, tail=0.12):
    y = lp(x, cut); n = min(len(y), int(tail*SR)); y[-n:] *= np.linspace(1, 0, n); return y
# 1 logo appears: soft shimmer
x = soft(S["shimmer"], 6000, .25); i0 = int(M(0.12)*SR); sfx[i0:i0+len(x)] += x*.3
# 2 search bar: typing + enter (unchanged from v3)
for i,t in enumerate(KEYS): add(f"key_{(i*7)%11:02d}",t,.4+0.1*((i*5)%3)/2)
add("enter",5.19,1.0)
# 2b plates: soft landing pop, then a gentle filtered air sweep while the row slides
x = soft(S["pop_lo"], 2500, .05); i0 = int(M(8.85)*SR); sfx[i0:i0+len(x)] += x*.12
x = load("whoosh_short"); x = soft(x, 9000, .2); i0 = int(M(9.5)*SR); sfx[i0:i0+len(x)] += x*.3
# 3 image wall flies in: the only swish of the video
x = soft(S["swish"], 5000, .15); i0 = int(M(11.1)*SR); sfx[i0:i0+len(x)] += x*.4
# 4 reserve button: click, then confirmation on the checkmark
add("key_04",17.42,.32)
def bell(f, dur=.9):
    n = int(dur*SR); tt = np.arange(n)/SR
    x = sum(a*np.sin(2*np.pi*f*r*tt)*np.exp(-tt*d) for r, a, d in [(1, 1, 5), (2.0, .35, 9), (3.0, .12, 14), (4.2, .06, 20)])
    return x*np.minimum(1, tt/.002)
ding = np.zeros(int(1.1*SR)); ding[:int(.9*SR)] += bell(1479.98)*.8; j = int(.085*SR); ding[j:j+int(.9*SR)] += bell(1975.53)
ding /= np.abs(ding).max(); i0 = int(M(18.0)*SR); sfx[i0:i0+len(ding)] += ding*.26
# 5 reviews light up (unchanged from v3)
for t in [20.5,20.9,21.3]: add("tick2",t,.6)
# 6 end logo: soft low thump
x = soft(S["thump"], 2500, .15); i0 = int(M(22.35)*SR); sfx[i0:i0+len(x)] += x*.09
# 7 DFA sign-off: one very quiet tick
x = soft(S["tick"], 3500, .08); i0 = int(M(25.95)*SR); sfx[i0:i0+len(x)] += x*.33


mix = music * 0.3 + sfx * 0.75
# stereo: slight width via delayed copy
L = mix; R = np.concatenate([np.zeros(12), mix[:-12]])
st = np.stack([L, R], 1); st /= max(1e-9, np.abs(st).max()) / 0.9
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok')

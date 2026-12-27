# Schlichte, lizenzfreie Hintergrundmusik (DFA-Ambient-Rezept): 84 BPM, E-Piano Am7-Fmaj7-Cmaj7-G6, Bass, leiser Shaker, leichter Kick
import sys, wave, numpy as np
out, dur = sys.argv[1], float(sys.argv[2]); sr = 48000
n = int((dur + 12) * sr); L = np.zeros(n); R = np.zeros(n)
bpm = 84; beat = 60 / bpm; bar = 4 * beat
def hz(m): return 440 * 2 ** ((m - 69) / 12)
chords = [[57,60,64,67],[53,57,60,64],[48,55,59,64],[55,59,62,64]]
roots = [45,41,36,43]
def ep(f, length, amp):
    t = np.arange(int(length*sr)) / sr
    env = np.exp(-t*1.6) * (1-np.exp(-t*80))
    s = (np.sin(2*np.pi*f*t) + 0.25*np.sin(2*np.pi*2*f*t)*np.exp(-t*4) + 0.08*np.sin(2*np.pi*3*f*t)*np.exp(-t*7))
    return amp * env * s * (1 + 0.05*np.sin(2*np.pi*4.5*t))
def add(buf, start, sig):
    i = int(start*sr)
    if i >= n: return
    j = min(n, i+len(sig)); buf[i:j] += sig[:j-i]
t0 = 0; k = 0; rng = np.random.default_rng(7)
while t0 < dur + bar:
    c = chords[k % 4]
    for hit in (0, 2.5*beat):
        for idx, m in enumerate(c):
            s = ep(hz(m), bar, 0.07 if hit == 0 else 0.045)
            off = hit + idx*0.012
            add(L, t0+off, s*(0.6+0.1*idx)); add(R, t0+off, s*(1.0-0.1*idx))
    tb = np.arange(int(bar*sr))/sr
    bass = 0.16*np.sin(2*np.pi*hz(roots[k%4])*tb)*np.exp(-tb*0.9)*(1-np.exp(-tb*40))
    add(L, t0, bass); add(R, t0, bass)
    for b in range(8):
        ts = np.arange(int(0.06*sr))/sr
        sh = rng.standard_normal(len(ts)) * np.exp(-ts*70) * (0.018 if b % 2 else 0.011)
        sh = np.diff(np.concatenate([[0], sh]))
        add(L, t0+b*beat/2, sh*0.8); add(R, t0+b*beat/2+0.004, sh)
    for b in (0, 2):
        tk = np.arange(int(0.25*sr))/sr
        kick = 0.22*np.sin(2*np.pi*(50+60*np.exp(-tk*30))*tk)*np.exp(-tk*12)
        add(L, t0+b*beat, kick); add(R, t0+b*beat, kick)
    t0 += bar; k += 1
st = np.stack([L, R], 1)[:int(dur*sr)]
st /= np.max(np.abs(st)) * 1.12
fo = int(1.5*sr); st[-fo:] *= np.linspace(1, 0, fo)[:, None]
fi = int(0.3*sr); st[:fi] *= np.linspace(0, 1, fi)[:, None]
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((st*32767).astype(np.int16).tobytes())

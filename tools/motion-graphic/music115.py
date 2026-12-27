"""Licence-free groove for the AusZeit video, modelled on the client's reference:
~115 BPM, B minor, deep 808 bass, punchy kick, clap on 2/4, swung hats, warm e-piano chords
with sidechain pump. Arrangement is locked to the video:
  0-1.55 s   intro, chords with opening filter
  1.55-3.63  groove in
  3.63-5.2   break while the URL is typed (only soft hats + filtered chords)
  5.2        drop on Enter
  22.4       last downbeat on the end logo, then chord pad only, fade out to 28.6
Usage: python3 music115.py out.npy [duration]"""
import sys, numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 28.6
N = int(SR * DUR)
BPM = 115.0; B = 60 / BPM; T0 = -0.017          # beat 10 lands on the Enter press at 5.20 s
rng = np.random.default_rng(11)
def bt(k): return T0 + k * B
def mf(m): return 440 * 2 ** ((m - 69) / 12)
def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x)
def place(buf, x, at, g=1.0):
    i0 = int(round(at * SR))
    if i0 < 0: x = x[-i0:]; i0 = 0
    e = min(len(buf), i0 + len(x))
    if e > i0: buf[i0:e] += x[:e - i0] * g

# ---------- instruments ----------
def kick():
    n = int(.42 * SR); tt = np.arange(n) / SR
    f = 46 + 110 * np.exp(-tt * 38)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7.5)
    x += .35 * rng.normal(0, 1, n) * np.exp(-tt * 300)          # click
    return np.tanh(x * 1.6) * .9
def bass808(f, dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) + .18 * np.sin(4 * np.pi * f * tt)
    env = np.minimum(1, tt / .006) * np.exp(-tt * 1.6)
    r = min(n, int(.05 * SR)); env[-r:] *= np.linspace(1, 0, r)
    return np.tanh(x * env * 1.8) * .8
def clap():
    n = int(.35 * SR); tt = np.arange(n) / SR
    nz = rng.normal(0, 1, n)
    env = np.exp(-tt * 28) + .5 * np.exp(-np.maximum(tt - .012, 0) * 28) * (tt > .012) + .35 * np.exp(-tt * 8)
    return filt(nz * env, 'bandpass', [900, 4200]) * .55
def hat(open_=False):
    n = int((.16 if open_ else .05) * SR); tt = np.arange(n) / SR
    return filt(rng.normal(0, 1, n), 'highpass', 7500) * np.exp(-tt * (18 if open_ else 90)) * .35
def epiano(f, dur, vel=1.0):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 4)
         + .12 * np.sin(2 * np.pi * 3.01 * f * tt) * np.exp(-tt * 9))
    x *= (1 + .15 * np.sin(2 * np.pi * 4.5 * tt))                 # tremolo, a bit of life
    env = np.minimum(1, tt / .008) * np.exp(-tt * .9)
    r = min(n, int(.12 * SR)); env[-r:] *= np.linspace(1, 0, r)
    return x * env * vel
def pluck(f, dur=.35):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * f * tt)) * .5 + np.sin(2 * np.pi * f * tt)
    return filt(x * np.exp(-tt * 11), 'lowpass', 3200) * .35

# chords per bar (MIDI): Bm9, Gmaj7, Em9, F#m7(11)
CH = [[59, 62, 66, 69, 73], [55, 59, 62, 66, 69], [52, 55, 59, 62, 66], [54, 57, 61, 64, 71]]
ROOT = [mf(35), mf(31), mf(40), mf(42)]          # B1, G1, E2, F#2

drums = np.zeros(N); bass = np.zeros(N); keys = np.zeros(N); arp = np.zeros(N)
nbeats = int((DUR - T0) / B) + 2
GROOVE = (3, 7)            # beats with full groove before the break
BREAK = (7, 10)
DROP_END = 43              # last downbeat (22.42 s) = end logo
def full(k): return (GROOVE[0] <= k < GROOVE[1]) or (BREAK[1] <= k < DROP_END)

K = kick(); C = clap()
for k in range(nbeats):
    bar, pos = divmod(k, 4)
    ci = bar % 4
    if full(k):
        if pos == 0 or (pos == 2 and bar % 2 == 1): place(drums, K, bt(k))
        if pos in (1, 3): place(drums, C, bt(k), .9)
        if pos == 2: place(drums, K, bt(k) + B / 2, .8)
    # hats: 16ths with swing, also softly in the break
    if (GROOVE[0] <= k < DROP_END):
        g = .55 if BREAK[0] <= k < BREAK[1] else 1.0
        for s in range(4):
            at = bt(k) + s * B / 4 + (.055 * B if s % 2 else 0)
            v = (.5, .25, .8, .3)[s] * g
            place(drums, hat(open_=(s == 2 and pos == 3)), at, v)
    # 808 bass pattern (beats in bar): 0 / 1.75 / 2.5 / 3.5
    if pos == 0 and (full(k) or k == BREAK[1]):
        r = ROOT[ci]
        for off, d, g in [(0, 1.5, 1), (1.75, .5, .7), (2.5, .9, .9), (3.5, .45, .6)]:
            if full(k + int(off)): place(bass, bass808(r, d * B), bt(k + off), g)
    # chords: long hit on the downbeat + short stab on the "and" of 3
    if pos == 0 and k < DROP_END:
        for m in CH[ci]: place(keys, epiano(mf(m), 4 * B, .22), bt(k))
        if full(k):
            for m in CH[ci]: place(keys, epiano(mf(m + 12), .45 * B, .09), bt(k + 2.5))
    # plucked arp in 8ths through the middle section for movement
    if 7.6 < bt(k) < 21.9 and full(k):
        tones = CH[ci][1:] + [CH[ci][2] + 12]
        for s in range(2):
            place(arp, pluck(mf(tones[(pos * 2 + s) % len(tones)] + 12)), bt(k) + s * B / 2, .5)

# end: one ringing Bm9 pad under the end logo and the DFA card
pad = np.zeros(N)
for m in CH[0]:
    n = N - int(bt(DROP_END) * SR); tt = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * mf(m) * d * tt) for d in (.997, 1.0, 1.003)) / 3
    place(pad, x * np.minimum(1, tt / .4) * .13, bt(DROP_END))
place(drums, K, bt(DROP_END), 1.0)
place(bass, bass808(ROOT[0], 3.0), bt(DROP_END), 1.0)

# filter sweeps: intro opens the chords, break closes them
tt = np.arange(N) / SR
open_ = np.clip((tt - .1) / 1.45, 0, 1)
brk = np.clip(1 - np.abs((tt - (bt(BREAK[0]) + bt(BREAK[1])) / 2) / ((bt(BREAK[1]) - bt(BREAK[0])) / 2)), 0, 1)
dark = filt(keys, 'lowpass', 600)
mixk = 1 - np.clip(1 - open_ + np.minimum(1, brk * 1.6) * .85, 0, 1)
keys = dark * (1 - mixk) + keys * mixk

# sidechain pump from the kick on chords, arp and pad
duck = np.ones(N)
for k in range(nbeats):
    bar, pos = divmod(k, 4)
    hits = []
    if full(k):
        if pos == 0 or (pos == 2 and bar % 2 == 1): hits.append(bt(k))
        if pos == 2: hits.append(bt(k) + B / 2)
    for h in hits:
        i0 = int(h * SR)
        if 0 <= i0 < N:
            n = min(N - i0, int(.28 * SR)); duck[i0:i0 + n] = np.minimum(duck[i0:i0 + n], .45 + .55 * (np.arange(n) / n) ** .7)

music = drums * .9 + filt(bass, 'lowpass', 400) * 1.0 + (keys * 1.0 + arp * .8 + pad) * duck
music = filt(music, 'highpass', 28)
fi = int(.35 * SR); fo = int(2.6 * SR)
fade = np.ones(N); fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo) ** 1.5
music = np.tanh(music * fade * 1.2)
music /= np.abs(music).max() + 1e-9
np.save(sys.argv[1], music.astype(np.float32))
print('music ok', round(DUR, 2), 's')

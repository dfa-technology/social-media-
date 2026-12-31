# KoiSora Neujahr v4: Schreibmaschinen-Einblendung (Buchstabe fuer Buchstabe) im koisora-untertitel-Look,
# Ziffern mit Versalziffern (lnum), Zaehler 2026 -> 2027. Schreibt die Klick-Zeiten nach v4/clicks.txt
import sys, os, json, numpy as np, random
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, '../ku/scripts'); import untertitel as U
U.FW, U.FY = U.lade_schriften('original')
U.GLOW[True] = (U.ACCENTS['hellblau']['glow'], U.GLOW[True][1]); U.GRAD[True] = U.ACCENTS['hellblau']['grad']
POS = {}
def _mask(text, yellow):   # wie im Skill, plus Versalziffern und Buchstaben-Positionen
    f = U.FY if yellow else U.FW
    track = (U.TRACK_YELLOW if yellow else U.TRACK_WHITE) * f.size
    x, pos = 0.0, []
    for ch in text:
        pos.append(x); x += f.getlength(ch, features=['lnum']) + track
    width = int(x - track) + 1; asc, desc = f.getmetrics()
    m = Image.new("L", (width + 2 * U.PAD, asc + desc + 2 * U.PAD), 0); d = ImageDraw.Draw(m)
    for ch, px in zip(text, pos): d.text((U.PAD + px, U.PAD), ch, font=f, fill=255, features=['lnum'])
    k = 1.0
    if yellow and U.YELLOW_SQUEEZE != 1:
        k = U.YELLOW_SQUEEZE; width = int(width * k); m = m.resize((width + 2 * U.PAD, m.height), Image.LANCZOS)
    POS[(text, yellow)] = [U.PAD + p * k for p in pos] + [U.PAD + width]
    return m, width, asc
U._mask = _mask
W, H, FPS = 1080, 1920, 60
DUR = 13.35; N = int(DUR * FPS)
def sp(text, acc):
    s = U.glow_sprite(text, acc); s['pos'] = POS[(text, acc)]; s['text'] = text; return s
TOP = 0.165 * H
b0 = TOP + U.S_WHITE * 0.72; b1 = b0 + U.S_WHITE * U.LINE_STEP; b2 = b1 + U.S_WHITE * 0.92 + U.S_WHITE * 0.06
L0, L1, LF = sp('Danke an euch alle', False), sp('für das Jahr', False), sp('Frohes neues Jahr', False)
N202, D6, D7 = sp('202', True), sp('6', True), sp('7', True)
random.seed(4)
clicks = []
def type_times(s, t0, step=0.042):
    ts, t = [], t0
    for ch in s['text']:
        ts.append(t)
        if ch != ' ': clicks.append((round(t, 4), 'key'))
        t += step * random.uniform(0.8, 1.25) * (1.6 if ch == ' ' else 1)
    return ts
OUT1, ROLL0, ROLL1, OUT2 = 11.0, 11.15, 11.45, 12.84
lines = []  # (sprite, x, baseline, char_times, t_out)
cxw = lambda s: (W - s['width']) / 2 - U.PAD
lines.append((L0, cxw(L0), b0, type_times(L0, 8.30), OUT1))
lines.append((L1, cxw(L1), b1, type_times(L1, 9.12), OUT1 + 0.04))
numw = N202['width'] + D6['width'] + 4; nx = (W - numw) / 2
t202 = type_times(N202, 9.68, 0.075); t6 = t202[-1] + 0.075 * 1.1; clicks.append((round(t6, 4), 'key'))
lines.append((N202, nx - U.PAD, b2, t202, OUT2))
lines.append((LF, cxw(LF), b1, type_times(LF, 11.55, 0.038), OUT2 - 0.02))
for k, t in enumerate(np.linspace(ROLL0, ROLL1 - 0.06, 4)): clicks.append((round(float(t), 4), 'tick'))
clicks.append((ROLL1, 'pling'))
REV = 0.07  # Einblendzeit pro Buchstabe
def colmask(s, times, t):
    pos = s['pos']; w = s['img'].width; a = np.zeros(w, np.float32)
    for i, ti in enumerate(times):
        v = min(max((t - ti) / REV, 0), 1)
        x0 = 0 if i == 0 else int(pos[i]); x1 = w if i == len(times) - 1 else int(pos[i + 1])
        a[x0:x1] = v
    return a
def draw(fr, s, x, base, times, t, t_out, extra_a=1.0):
    if t < times[0]: return
    a = colmask(s, times, t) * extra_a
    blur = 0
    if t >= t_out:
        v = (t - t_out) / 0.16
        if v >= 1: return
        a = a * (1 - v); blur = int(round(12 * v))
    img = s['img']
    if blur: img = img.filter(ImageFilter.GaussianBlur(blur))
    al = np.asarray(img.getchannel('A'), np.float32) * a[None, :]
    im = img.copy(); im.putalpha(Image.fromarray(al.astype(np.uint8)))
    # frisch getippter Buchstabe: kleiner Ruck von unten
    fr.alpha_composite(im, (int(x), int(base - s['asc'] - U.PAD)))
os.makedirs('v4/tx', exist_ok=True)
for n in range(N):
    t = n / FPS; fr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for s, x, base, times, t_out in lines: draw(fr, s, x, base, times, t, t_out)
    # letzte Ziffer
    if t >= t6 and t < OUT2 + 0.16:
        dx = nx + N202['width'] + 4 - U.PAD; fade = 1 if t < OUT2 else 1 - (t - OUT2) / 0.16
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        def put(s, y, a, bl):
            img = s['img'].filter(ImageFilter.GaussianBlur(bl)) if bl else s['img']
            if a < 1: img = img.copy(); img.putalpha(img.getchannel('A').point(lambda v: int(v * a)))
            layer.alpha_composite(img, (int(dx), int(y)))
        y0 = b2 - D6['asc'] - U.PAD
        if t < ROLL0:
            put(D6, y0, min(1, (t - t6) / REV) * fade, 0)
        else:
            g = 1 - (1 - min(1, (t - ROLL0) / (ROLL1 - ROLL0))) ** 3; hgt = 110
            if g < 1: put(D6, y0 - hgt * g, (1 - g) * fade, int(round(8 * g)))
            put(D7, y0 + hgt * (1 - g), g * fade, int(round(8 * (1 - g))))
        fr.alpha_composite(layer)
    fr.save(f'v4/tx/t_{n:04d}.png')
open('v4/clicks.json', 'w').write(json.dumps(clicks))
print('ok', N, len(clicks))

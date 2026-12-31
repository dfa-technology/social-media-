# KoiSora-Neujahr v2: Text im Stil koisora-untertitel (Sprites/Glow/Glanz aus dem Skill) + Zaehler 2026 -> 2027
import sys, os, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, '../ku/scripts'); import untertitel as U
U.FW, U.FY = U.lade_schriften('original')
U.GLOW[True] = (U.ACCENTS['hellblau']['glow'], U.GLOW[True][1]); U.GRAD[True] = U.ACCENTS['hellblau']['grad']
W, H, FPS = 1080, 1920, 60; DUR = 9.2; N = int(DUR * FPS)
CUT3, CUT4 = 3.6, 6.6
ease = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 3
def sp(text, acc): return U.glow_sprite(text, acc)
L0 = sp('Danke an euch alle', False); L1 = sp('für das Jahr', False)
N202 = sp('202', True); D6 = sp('6', True); D7 = sp('7', True); LF = sp('Frohes neues Jahr', False)
TOP = 0.165 * H
b0 = TOP + U.S_WHITE * 0.72; b1 = b0 + U.S_WHITE * U.LINE_STEP; b2 = b1 + U.S_WHITE * 0.92
def cx(w): return (W - w) / 2 - U.PAD
gap = 0  # Ziffern direkt aneinander
numw = N202['width'] + D6['width'] + 6
nx = (W - numw) / 2
# Elemente: (sprite, x, baseline, t_in, offset, t_out)
items = [
    (L0, cx(L0['width']), b0, CUT3 + 0.15, (-290, 0), CUT4 + 0.02),
    (L1, cx(L1['width']), b1, CUT3 + 0.50, (320, 60), CUT4 + 0.08),
    (N202, nx - U.PAD, b2 + U.S_WHITE * 0.06, CUT3 + 0.85, (0, 180), 8.92),
    (LF, cx(LF['width']), b1, CUT4 + 0.62, (-290, 0), 8.85),
]
ROLL0, ROLL1 = CUT4 + 0.28, CUT4 + 0.58
cache = {}
def put(frame, s, x, y, a, blur, sweep_u=None):
    img = s['img']
    if sweep_u is not None and 0 <= sweep_u < 1 and blur < 0.5: img = Image.alpha_composite(img, U.sweep_layer(s, sweep_u))
    r = round(blur)
    if r > 0:
        k = (id(s), r)
        if k not in cache: cache[k] = s['img'].filter(ImageFilter.GaussianBlur(r))
        img = cache[k]
    if a < 1: img = img.copy(); img.putalpha(img.getchannel('A').point(lambda v: int(v * a)))
    frame.alpha_composite(img, (int(x), int(y)))
def anim(t, t_in, off, t_out):
    a, blur, dx, dy = 1, 0, 0, 0
    u = (t - t_in + 0.1) / 0.3
    if u < 0: return None
    if u < 1: e = ease(u); a = min(1, 0.2 + u * 2); blur = 16 * (1 - e); dx, dy = off[0] * (1 - e), off[1] * (1 - e)
    if t >= t_out:
        v = (t - t_out) / 0.16
        if v >= 1: return None
        a *= 1 - v; blur = max(blur, 12 * v)
    return a, blur, dx, dy
os.makedirs('tx', exist_ok=True)
for n in range(N):
    t = n / FPS; fr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for s, x, base, t_in, off, t_out in items:
        r = anim(t, t_in, off, t_out)
        if r is None: continue
        a, blur, dx, dy = r
        put(fr, s, x + dx, base - s['asc'] - U.PAD + dy, a, blur, (t - t_in - 0.3) / 0.53)
    # letzte Ziffer: 6 fliegt mit der 202 ein, rollt dann zur 7
    r = anim(t, CUT3 + 0.85, (0, 180), 8.92)
    if r is not None:
        a, blur, dx, dy = r
        dxp = nx + N202['width'] - U.PAD + 6
        yb = b2 + U.S_WHITE * 0.06
        if t < ROLL0:
            put(fr, D6, dxp + dx, yb - D6['asc'] - U.PAD + dy, a, blur)
        else:
            g = ease((t - ROLL0) / (ROLL1 - ROLL0)); hgt = 120
            # Rollfenster: nur der Ziffernbereich, oben/unten weich ausgeblendet
            layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            put(layer, D6, dxp, yb - D6['asc'] - U.PAD - hgt * g, (1 - g) * a, 10 * g)
            put(layer, D7, dxp, yb - D7['asc'] - U.PAD + hgt * (1 - g), g * a, 10 * (1 - g), (t - ROLL1) / 0.53)
            fr.alpha_composite(layer)
    fr.save(f'tx/t_{n:04d}.png')
print('ok', N)

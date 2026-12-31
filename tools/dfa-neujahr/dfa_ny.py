# DFA Technology – Neujahrsgruss 2027 an Kunden (Layout wie KoiSora-Fusion, DFA-Branding schwarz + Neongruen #35DF59)
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1350
FONT = '../ny/ku/fonts/Inter[opsz,wght].ttf'
def font(size, wght, opsz=32):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([opsz, wght]); return f
GREEN = (53, 223, 89)
# ---------- Hintergrund ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W * .62) / W) ** 2 + ((yy - H * .36) / H) ** 2)
base = np.zeros((H, W, 3), np.float32) + np.array([6, 8, 7])
base += np.array([5, 24, 11]) * np.clip(1 - r * 1.6, 0, 1)[..., None] ** 1.5          # gruener Schimmer
bg = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
# Perspektiv-Raster unten (Tech-Look)
grid = Image.new('L', (W, H), 0); g = ImageDraw.Draw(grid); hy = 880
for i in range(-14, 15):
    g.line([(W / 2 + i * 26, hy), (W / 2 + i * 190, H + 40)], fill=255, width=1)
y = hy; step = 6
while y < H + 20:
    g.line([(0, y), (W, y)], fill=255, width=1); step *= 1.28; y += step
fade = np.clip((yy - hy) / 220, 0, 1) * np.clip(1 - np.abs(xx - W / 2) / (W * .75), 0, 1)
ga = np.asarray(grid, np.float32) / 255 * fade * 0.0   # v2: Raster aus (cleaner)
base = base * (1 - ga[..., None]) + np.array(GREEN) * ga[..., None]
# Adler als grosses Wasserzeichen
eagle = Image.open('dl/dfa-eagle-transparent.png'); ew = 980; eagle = eagle.resize((ew, int(eagle.height * ew / eagle.width)), Image.LANCZOS)
ea = np.zeros((H, W), np.float32); ex, ey = W - ew + 230, 330
e_al = np.asarray(eagle.getchannel('A'), np.float32) / 255
x0, y0 = max(ex, 0), max(ey, 0); x1, y1 = min(ex + eagle.width, W), min(ey + eagle.height, H)
ea[y0:y1, x0:x1] = e_al[y0 - ey:y1 - ey, x0 - ex:x1 - ex] * .0   # v2: Wasserzeichen aus
base = base * (1 - ea[..., None]) + np.array(GREEN) * ea[..., None]
# ---------- Feuerwerk ----------
def burst(d, cx, cy, R, col, n, seed, droop=.30, width=2):
    rng = np.random.default_rng(seed); col = np.array(col, float)
    for k in range(n):
        a = rng.uniform(0, 2 * np.pi); L = R * rng.uniform(.55, 1.0); pts = []
        for j in range(22):
            t = j / 21; e = 1 - (1 - t) ** 2
            pts.append((cx + np.cos(a) * L * e, cy + np.sin(a) * L * e + droop * R * t ** 2.2))
        for j in range(len(pts) - 1):
            v = (j / (len(pts) - 1)) ** 1.3 * rng.uniform(.75, 1)
            d.line([pts[j], pts[j + 1]], fill=tuple(int(q * v) for q in col), width=width)
        x, y = pts[-1]; rr = rng.uniform(1.2, 2.4); d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tuple(int(q) for q in col))
        for _ in range(rng.integers(0, 3)):
            d.point((x + rng.normal(0, 10), y + rng.uniform(8, 60)), fill=tuple(int(q * .7) for q in col))
LG, WH = (150, 255, 175), (235, 248, 240)
lay = Image.new('RGB', (W, H), 0); d = ImageDraw.Draw(lay)
burst(d, 790, 260, 250, GREEN, 140, 2, droop=.40)
burst(d, 1000, 80, 120, WH, 80, 3)
rng = np.random.default_rng(9)
for _ in range(60):
    x, y = rng.uniform(450, W), rng.uniform(0, H * .6); c = GREEN if rng.random() < .6 else WH; v = rng.uniform(.25, .6)
    d.line([(x, y), (x + rng.normal(0, .6), y + rng.uniform(3, 8))], fill=tuple(int(q * v) for q in c), width=2)
a = np.asarray(lay, np.float32)
glow = a + 1.3 * np.asarray(lay.filter(ImageFilter.GaussianBlur(4)), np.float32) + .9 * np.asarray(lay.filter(ImageFilter.GaussianBlur(16)), np.float32) + .35 * np.asarray(lay.filter(ImageFilter.GaussianBlur(50)), np.float32)
out = 255 - (255 - np.clip(base, 0, 255)) * (1 - np.clip(glow, 0, 255) / 255)
canvas = Image.fromarray(out.astype(np.uint8)).convert('RGBA')
# ---------- Text ----------
def text(c, xy, s, f, fill, track=0.0, shadow=.6, glow=None):
    lay = Image.new('RGBA', c.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(lay); x, y = xy
    for ch in s: dd.text((x, y), ch, font=f, fill=fill); x += f.getlength(ch) + track * f.size
    al = lay.getchannel('A')
    sh = Image.new('RGBA', c.size, (0, 0, 0, 0)); sh.putalpha(al.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * shadow)))
    c.alpha_composite(sh, (0, 4))
    if glow:
        gl = Image.new('RGBA', c.size, glow + (0,)); gl.putalpha(al.filter(ImageFilter.GaussianBlur(28)).point(lambda v: int(v * .22))); c.alpha_composite(gl)
    c.alpha_composite(lay); return x
WHITE, CREAM = (255, 255, 255, 255), (244, 244, 238, 255)
X = 85
fh = font(46, 650); text(canvas, (X, 357), 'Frohes', fh, WHITE, -.01); text(canvas, (X, 411), 'neues Jahr', fh, WHITE, -.01)
fb = font(398, 720); asc = fb.getbbox('2')[1]; y = 497 - asc
x = text(canvas, (X - 8, y), '20', fb, CREAM, -.045, .45); text(canvas, (x, y), '27', fb, GREEN + (255,), -.045, .45, glow=GREEN)
text(canvas, (X, 1010), 'Danke für 2026.', font(46, 700), WHITE, -.015)
# Icons (Linienstil wie der Adler)
ic = Image.new('RGBA', (W, H), (0, 0, 0, 0)); di = ImageDraw.Draw(ic); G = GREEN + (255,); S = 4
def heart(cx, cy, s):
    t = np.linspace(0, 2 * np.pi, 120); px = 16 * np.sin(t) ** 3; py = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    di.line([(cx + a * s, cy + b * s) for a, b in zip(px, py)] + [(cx + px[0] * s, cy + py[0] * s)], fill=G, width=S, joint='curve')
def browser(cx, cy):
    di.rounded_rectangle([cx - 30, cy - 22, cx + 30, cy + 22], 5, outline=G, width=S); di.line([(cx - 30, cy - 10), (cx + 30, cy - 10)], fill=G, width=S)
    for k in range(3): di.ellipse([cx - 25 + k * 8, cy - 18, cx - 21 + k * 8, cy - 14], fill=G)
    di.line([(cx + 6, cy + 2), (cx + 6, cy + 30), (cx + 13, cy + 23), (cx + 22, cy + 32)], fill=G, width=S - 1)   # Mauszeiger
def bubbles(cx, cy):
    di.rounded_rectangle([cx - 32, cy - 22, cx + 10, cy + 6], 8, outline=G, width=S); di.line([(cx - 24, cy + 6), (cx - 28, cy + 16), (cx - 16, cy + 6)], fill=G, width=S)
    di.rounded_rectangle([cx - 8, cy - 6, cx + 32, cy + 20], 8, outline=G, width=S); di.line([(cx + 24, cy + 20), (cx + 28, cy + 30), (cx + 16, cy + 20)], fill=G, width=S)
fr, fs = font(26, 400, 14), font(26, 650, 14)
items = [(heart, 'Für euer', 'Vertrauen'), (browser, 'für jedes', 'Projekt'), (bubbles, 'für die gute', 'Zusammenarbeit')]
IW, IG, GAP = 64, 16, 58          # Icon-Breite, Icon-Text-Abstand, gleicher Abstand zwischen den drei Punkten
tw = [max(sum(fr.getlength(c) for c in l1), sum(fs.getlength(c) for c in l2)) for _, l1, l2 in items]
xs, xc = [], X
for w_ in tw: xs.append(xc); xc += IW + IG + w_ + GAP
for (fn, l1, l2), x_ in zip(items, xs):
    if fn is heart: heart(x_ + IW / 2, 1100, 1.8)
    else: fn(x_ + IW / 2, 1100)
gi = Image.new('RGBA', (W, H), GREEN + (0,)); gi.putalpha(ic.getchannel('A').filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * .0)))
canvas.alpha_composite(gi); canvas.alpha_composite(ic)
for (fn, l1, l2), x_ in zip(items, xs):
    text(canvas, (x_ + IW + IG, 1070), l1, fr, (236, 240, 236, 240)); text(canvas, (x_ + IW + IG, 1102), l2, fs, WHITE)
print('Positionen', [round(v) for v in xs], 'Ende', round(xc - GAP))
text(canvas, (X, 1185), 'Wir freuen uns auf 2027 mit euch.', font(26, 400, 14), (236, 240, 236, 240))
x = text(canvas, (X, 1240), 'Euer DFA Technology Team', font(26, 650, 14), WHITE)
hz = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dh = ImageDraw.Draw(hz); t = np.linspace(0, 2 * np.pi, 80); cx, cy, s = x + 22, 1254, .62
dh.polygon([(cx + 16 * np.sin(q) ** 3 * s, cy - (13 * np.cos(q) - 5 * np.cos(2 * q) - 2 * np.cos(3 * q) - np.cos(4 * q)) * s) for q in t], fill=G); canvas.alpha_composite(hz)
# ---------- Logo ----------
lg = Image.open('dl/dfa-logo-transparent.png'); lw = 300; lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
gl = Image.new('RGBA', (lg.width + 120, lg.height + 120), GREEN + (0,)); al = Image.new('L', gl.size, 0); al.paste(lg.getchannel('A'), (60, 60))
gl.putalpha(al.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * .15))); canvas.alpha_composite(gl, (X - 60, 70 - 60)); canvas.alpha_composite(lg, (X, 70))
canvas.convert('RGB').save('DFA_Neujahr_2027_4x5.jpg', quality=95, subsampling=0)
print('ok')

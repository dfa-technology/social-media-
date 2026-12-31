# KoiSora Neujahr 2027 – Fusion: Layout von Ennis' Entwurf + eigenes Bar-Foto als Hintergrund
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1350
FONT = '../ku/fonts/Inter[opsz,wght].ttf'
def font(size, wght, opsz=32):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([opsz, wght]); return f
# ---------- Hintergrund: Bar-Foto, veredelt + dunkel/warm ----------
src = cv2.imread('src.jpg'); img = cv2.fastNlMeansDenoisingColored(src, None, 3, 3, 7, 21)
s = W / img.shape[1]; img = cv2.resize(img, (W, int(img.shape[0] * s)), interpolation=cv2.INTER_AREA)
y0 = 390; img = img[y0:y0 + H]
f = img.astype(np.float32) / 255
f = f[..., ::-1]                                                     # RGB
lum = f.mean(2, keepdims=True); f = lum + (f - lum) * 0.85          # etwas entsaettigt
f = f * np.array([1.0, 0.86, 0.66]) * 0.50                          # warm + dunkel
yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W * .55) / W) ** 2 + ((yy - H * .45) / H) ** 2); f *= (1 - .55 * np.clip(r - .2, 0, 1))[..., None]
g = np.clip((yy - H * .70) / (H * .30), 0, 1) ** 1.2; f *= (1 - .55 * g)[..., None]   # unten dunkler fuer Text
g = np.clip(1 - xx / (W * .55), 0, 1) ** 2; f *= (1 - .25 * g)[..., None]             # links dunkler fuer Text
base = np.clip(f * 255, 0, 255)
# ---------- Feuerwerk ----------
def burst(lay, d, cx, cy, R, col, n, seed, droop=.30, width=2):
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
            sx, sy = x + rng.normal(0, 10), y + rng.uniform(8, 60); d.point((sx, sy), fill=tuple(int(q * .7) for q in col))
    pass
GOLD, RED, WARM = (255, 214, 140), (255, 88, 52), (255, 236, 196)
lay = Image.new('RGB', (W, H), 0); d = ImageDraw.Draw(lay)
burst(lay, d, 480, 185, 165, RED, 170, 1)
burst(lay, d, 790, 255, 285, GOLD, 230, 2, droop=.42)
burst(lay, d, 995, 80, 150, WARM, 120, 3)
burst(lay, d, 55, 640, 175, GOLD, 150, 4)
burst(lay, d, 1010, 690, 205, RED, 170, 5)
rng = np.random.default_rng(9)
for _ in range(260):                                                 # fallende Funken
    x, y = rng.uniform(0, W), rng.uniform(0, H * .85); c = GOLD if rng.random() < .7 else RED; v = rng.uniform(.3, .9)
    d.line([(x, y), (x + rng.normal(0, .6), y + rng.uniform(3, 9))], fill=tuple(int(q * v) for q in c), width=2)
a = np.asarray(lay, np.float32)
glow = a + 1.4 * np.asarray(lay.filter(ImageFilter.GaussianBlur(4)), np.float32) + 0.9 * np.asarray(lay.filter(ImageFilter.GaussianBlur(16)), np.float32) + .8 * np.asarray(lay.filter(ImageFilter.GaussianBlur(50)), np.float32)
out = 255 - (255 - base) * (1 - np.clip(glow, 0, 255) / 255)
canvas = Image.fromarray(out.astype(np.uint8)).convert('RGBA')
# ---------- Text ----------
def text(c, xy, s, f, fill, track=0.0, shadow=.55):
    lay = Image.new('RGBA', c.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(lay); x, y = xy
    for ch in s: dd.text((x, y), ch, font=f, fill=fill); x += f.getlength(ch) + track * f.size
    sh = Image.new('RGBA', c.size, (0, 0, 0, 0)); sh.putalpha(lay.getchannel('A').filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * shadow)))
    c.alpha_composite(sh, (0, 4)); c.alpha_composite(lay); return x
WHITE, CREAM, KOIRED = (255, 255, 255, 255), (244, 239, 229, 255), (226, 52, 40, 255)
X = 85
fh = font(46, 650); text(canvas, (X, 357), 'Frohes', fh, WHITE, -.01); text(canvas, (X, 411), 'neues Jahr', fh, WHITE, -.01)
fb = font(398, 720)
asc = fb.getbbox('2')[1]; y = 497 - asc
x = text(canvas, (X - 8, y), '20', fb, CREAM, -.045, .35); text(canvas, (x, y), '27', fb, KOIRED, -.045, .35)
text(canvas, (X, 1040), 'Danke für 2026.', font(46, 700), WHITE, -.015)
fr = font(25, 400, 14)
text(canvas, (X, 1114), 'Für jeden Besuch, jedes Lachen und jeden', fr, (236, 230, 220, 240))
text(canvas, (X, 1153), 'gemeinsamen Abend. Wir freuen uns auf 2027 mit euch.', fr, (236, 230, 220, 240))
text(canvas, (X, 1238), 'Euer KoiSora-Team', font(25, 650, 14), WHITE)
# ---------- Logo ----------
lg = Image.open('../logo_cut.png'); lw = 235; lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
sh = Image.new('RGBA', (lg.width + 80, lg.height + 80), (0, 0, 0, 0)); al = Image.new('L', sh.size, 0); al.paste(lg.getchannel('A'), (40, 40))
sh.putalpha(al.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .5))); canvas.alpha_composite(sh, (X - 40, 80 - 40 + 5)); canvas.alpha_composite(lg, (X, 80))
canvas.convert('RGB').save('KoiSora_Neujahr_2027_Fusion_4x5.jpg', quality=95, subsampling=0)
print('ok')

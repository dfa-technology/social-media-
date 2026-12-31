# KoiSora Neujahrs-Bildpost: Bildbearbeitung + Schrift im koisora-untertitel-Look (Versalziffern)
import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '../ku/scripts'); import untertitel as U
SC = float(sys.argv[1]) if len(sys.argv) > 1 else 0.8
src = cv2.imread('src.jpg')
# --- Bild veredeln ---
img = cv2.fastNlMeansDenoisingColored(src, None, 3, 3, 7, 21)
lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB); L, A, B = cv2.split(lab)
cl = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8)).apply(L)
L = cv2.addWeighted(L, 0.45, cl, 0.55, 0)
img = cv2.cvtColor(cv2.merge([L, A, B]), cv2.COLOR_LAB2BGR).astype(np.float32) / 255
x = np.linspace(0, 1, 256)
curve = np.interp(x, [0, .2, .5, .8, 1], [0, .25, .57, .86, 1])          # Schatten anheben, heller
img = np.interp(img, x, curve)
img[..., 2] *= 1.03; img[..., 0] *= 0.97                                 # leicht waermer
hsv = cv2.cvtColor(np.clip(img, 0, 1).astype(np.float32), cv2.COLOR_BGR2HSV); hsv[..., 1] *= 1.10
img = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
img = np.clip(img * 255, 0, 255).astype(np.uint8)
def finish(crop, W, H, top_dark):
    im = cv2.resize(crop, (W, H), interpolation=cv2.INTER_AREA)
    bl = cv2.GaussianBlur(im, (0, 0), 1.1); im = cv2.addWeighted(im, 1.55, bl, -0.55, 0)   # schaerfen
    f = im.astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .75)) ** 2)
    f *= (1 - 0.22 * np.clip(r - 0.45, 0, 1) ** 1.6)[..., None]                         # Vignette
    g = np.clip(1 - yy / (H * top_dark), 0, 1) ** 1.5; f *= (1 - 0.38 * g)[..., None]   # oben abdunkeln fuer Text
    return Image.fromarray(cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)).convert('RGBA')
# --- Schrift ---
U.S_WHITE, U.S_YELLOW = int(90 * SC), int(134 * SC)
U.FW, U.FY = U.lade_schriften('original')
GOLD = dict(glow=(236, 186, 96), grad=[(255, 246, 214), (232, 190, 105), (176, 128, 52)])   # Messing-Gold wie der KoiSora-Schriftzug
U.GLOW[True] = (GOLD['glow'], [(6, 0.55), (18, 0.45), (45, 0.32)]); U.GRAD[True] = GOLD['grad']
def _mask(text, yellow):
    f = U.FY if yellow else U.FW; track = (U.TRACK_YELLOW if yellow else U.TRACK_WHITE) * f.size
    xs, px = [], 0.0
    for ch in text: xs.append(px); px += f.getlength(ch, features=['lnum']) + track
    width = int(px - track) + 1; asc, desc = f.getmetrics()
    m = Image.new('L', (width + 2 * U.PAD, asc + desc + 2 * U.PAD), 0); d = ImageDraw.Draw(m)
    for ch, p in zip(text, xs): d.text((U.PAD + p, U.PAD), ch, font=f, fill=255, features=['lnum'])
    if yellow: width = int(width * U.YELLOW_SQUEEZE); m = m.resize((width + 2 * U.PAD, m.height), Image.LANCZOS)
    return m, width, asc
U._mask = _mask
def line(canvas, white, year, base):
    a, b = U.glow_sprite(white, False), U.glow_sprite(year, True); gap = int(46 * SC)
    tw = a['width'] + gap + b['width']; x0 = (canvas.width - tw) / 2
    canvas.alpha_composite(a['img'], (int(x0 - U.PAD), int(base - a['asc'] - U.PAD)))
    canvas.alpha_composite(b['img'], (int(x0 + a['width'] + gap - U.PAD), int(base - b['asc'] - U.PAD)))
def sig(canvas, text, base):
    f = ImageFont.truetype('../ku/fonts/Montserrat[wght].ttf', int(46 * SC)); f.set_variation_by_axes([560])
    ss = 2; tr = 0.04 * f.size
    w = sum(f.getlength(ch) + tr for ch in text) - tr
    lay = Image.new('L', (int(w * ss) + 40, int(f.size * 1.6 * ss)), 0)
    fb = ImageFont.truetype('../ku/fonts/Montserrat[wght].ttf', int(46 * SC) * ss); fb.set_variation_by_axes([560])
    d = ImageDraw.Draw(lay); x = 20
    for ch in text: d.text((x, 0), ch, font=fb, fill=255); x += fb.getlength(ch) + tr * ss
    m = lay.resize((lay.width // ss, lay.height // ss), Image.LANCZOS)
    from PIL import ImageFilter
    x0 = int((canvas.width - w) / 2) - 10; y0 = int(base - f.getmetrics()[0])
    sh = Image.new('RGBA', m.size, (0, 0, 0, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * .75)))
    canvas.alpha_composite(sh, (x0, y0 + 3))
    fill = Image.new('RGBA', m.size, (255, 250, 240, 0)); fill.putalpha(m.point(lambda v: int(v * .95)))
    canvas.alpha_composite(fill, (x0, y0))
def sig2(canvas, text, base):
    fw = U.FW; f = ImageFont.truetype('../ku/fonts/Montserrat[wght].ttf', int(60 * SC)); f.set_variation_by_axes([780]); U.FW = f
    a = U.glow_sprite(text, False); U.FW = fw
    canvas.alpha_composite(a['img'], (int((canvas.width - a['width']) / 2 - U.PAD), int(base - a['asc'] - U.PAD)))
from PIL import ImageFilter
def fireworks(canvas, bursts):
    W, H = canvas.size; lay = Image.new('RGB', (W, H), 0); d = ImageDraw.Draw(lay)
    for cx, cy, R, col, n, seed in bursts:
        r = np.random.default_rng(seed); col = np.array(col, float)
        for k in range(n):
            a = 2 * np.pi * k / n + r.uniform(-.06, .06); L = R * r.uniform(.7, 1.0); pts = []
            for j in range(14):
                t = .35 + .65 * j / 13; x = cx + np.cos(a) * L * t; y = cy + np.sin(a) * L * t + .18 * R * t ** 2
                pts.append((x, y))
            for j in range(len(pts) - 1):
                v = (j / (len(pts) - 1)) ** 1.6; c = tuple(int(q * v) for q in col)
                d.line([pts[j], pts[j + 1]], fill=c, width=2 if j < 9 else 3)
            x, y = pts[-1]; rr = r.uniform(2, 3.6); d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tuple(int(min(255, q * 1.1)) for q in col))
            if r.random() < .35:                                         # kleine Funken
                for _ in range(2):
                    sx, sy = x + r.uniform(-14, 14), y + r.uniform(4, 26); d.point((sx, sy), fill=tuple(int(q * .8) for q in col))
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(255, 240, 210))
    a = np.asarray(lay, np.float32)
    glow = a + 1.3 * np.asarray(lay.filter(ImageFilter.GaussianBlur(5)), np.float32) + 1.0 * np.asarray(lay.filter(ImageFilter.GaussianBlur(18)), np.float32)
    base = np.asarray(canvas.convert('RGB'), np.float32)
    out = 255 - (255 - base) * (1 - np.clip(glow, 0, 255) / 255)            # Screen-Blend
    return Image.fromarray(out.astype(np.uint8)).convert('RGBA')
def logo(canvas, cx, cy, w):
    lg = Image.open('../logo_cut.png'); h = int(lg.height * w / lg.width); lg = lg.resize((w, h), Image.LANCZOS)
    P = 60; al = Image.new('L', (w + 2 * P, h + 2 * P), 0); al.paste(lg.getchannel('A'), (P, P))
    x0, y0 = int(cx - w / 2 - P), int(cy - h / 2 - P)
    sh = Image.new('RGBA', al.size, (0, 0, 0, 0)); sh.putalpha(al.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .7)))
    canvas.alpha_composite(sh, (x0, y0 + 8))
    gl = Image.new('RGBA', al.size, (255, 214, 140, 0)); gl.putalpha(al.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * .45)))
    canvas.alpha_composite(gl, (x0, y0))
    canvas.alpha_composite(lg, (x0 + P, y0 + P))
def make(crop, W, H, y1, top_dark, out, fw=(), lg=None):
    c = finish(crop, W, H, top_dark)
    c = fireworks(c, fw)
    line(c, 'Danke für das Jahr', '2026', y1)
    line(c, 'Frohes neues Jahr', '2027', y1 + int(175 * SC))
    sig2(c, 'wünscht euch das KoiSora-Team', y1 + int(290 * SC))
    if lg: logo(c, *lg)
    c.convert('RGB').save(out, quality=95, subsampling=0)
h, w = img.shape[:2]
# Feed 4:5
ch = int(w * 5 / 4); y0 = 300; make(img[y0:y0 + ch], 1080, 1350, 150, 0.28, 'KoiSora_Neujahr_2027_Post_4x5.jpg',
     fw=[(150, 560, 125, (255, 206, 120), 64, 1), (225, 470, 70, (255, 128, 112), 40, 2), (935, 545, 130, (255, 206, 120), 64, 3), (850, 455, 72, (255, 240, 214), 40, 4), (70, 40, 75, (255, 240, 214), 36, 5), (1015, 50, 80, (255, 128, 112), 36, 6)],
     lg=(540, 545, 300))
# Story 9:16
cw = int(h * 9 / 16); x0 = (w - cw) // 2; make(img[:, x0:x0 + cw], 1080, 1920, 300, 0.28, 'KoiSora_Neujahr_2027_Story_9x16.jpg',
     fw=[(150, 780, 135, (255, 206, 120), 64, 1), (230, 680, 78, (255, 128, 112), 40, 2), (935, 765, 140, (255, 206, 120), 64, 3), (850, 665, 80, (255, 240, 214), 40, 4), (110, 170, 90, (255, 240, 214), 40, 5), (975, 160, 95, (255, 128, 112), 40, 6)],
     lg=(540, 760, 340))
print('ok')

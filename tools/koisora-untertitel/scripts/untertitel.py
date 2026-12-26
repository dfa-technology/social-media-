"""Untertitel im Koisora-Stil: Wort-fuer-Wort-Einflug, Akzentwoerter, Glow, Glanzstreifen.

Aufruf:
  python untertitel.py <timeline.py> <video_ein> <video_aus.mp4> [--akzent blau|gruen|gelb] [--schrift video|original]

Benoetigt: Python 3, pillow, numpy, ffmpeg/ffprobe im PATH.
Alle Pixelwerte gelten fuer 1080x1920, alle Zeiten sind Frames auf 30-fps-Basis (Sekunde * 30).
"""
import argparse, os, runpy, shutil, subprocess, tempfile
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "..", "fonts")
W, H, FPS = 1080, 1920, 60

# ---------------- Schrift ----------------
WIN = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")
SCHRIFTEN = {   # (weiss, Achse wght), (Akzent, Achse wght)
    # exakt die Schriften aus dem fertigen Tisch-7-Video (nur auf Windows vorhanden)
    "video": ((os.path.join(WIN, "segoeuib.ttf"), None), (os.path.join(WIN, "georgiaz.ttf"), None)),
    # naeher am Referenzvideo 1022(1) (2).mov, liegt im Paket
    "original": ((os.path.join(FONT_DIR, "Montserrat[wght].ttf"), 860),
                 (os.path.join(FONT_DIR, "PlayfairDisplay-Italic[wght].ttf"), 760)),
}
S_WHITE, S_YELLOW = 90, 134                 # Schriftgroessen: weiss, Akzent
TRACK_WHITE, TRACK_YELLOW = -0.045, -0.02   # Laufweite in em
YELLOW_SQUEEZE = 0.74                       # Akzentschrift horizontal gestaucht
LINE_STEP = 0.75                            # Zeilenabstand (x S_WHITE), Zeilen ueberlappen leicht
TOP_Y = 0.597 * H                           # Oberkante erste Zeile, falls das Segment nichts anderes angibt

# ---------------- Animation (30-fps-Basis) ----------------
IN_DUR, OUT_DUR, OUT_STAGGER = 9, 4, 2      # Einflug, Ausblenden, Versatz pro Zeile
IN_LEAD = 3                                 # Einflug startet 3 Frames vor dem Wort
IN_BLUR, OUT_BLUR = 16, 12
# Einflugrichtung nach Reihenfolge: von links, von rechts unten, dann von unten
OFFSETS = [(-290, 0), (320, 60), (-40, 180), (60, 180), (0, 180)]

# ---------------- Glow / Glanz ----------------
PAD = 100
# Akzentfarben (Option --akzent); neue Farbe: einfach einen Eintrag ergaenzen
ACCENTS = {
    "gelb": dict(glow=(255, 196, 40), grad=[(255, 246, 170), (255, 214, 0), (236, 150, 0)]),
    "gruen": dict(glow=(40, 255, 120), grad=[(215, 255, 200), (45, 230, 95), (0, 160, 75)]),
    "blau": dict(glow=(40, 150, 255), grad=[(205, 235, 255), (40, 150, 255), (10, 80, 220)]),
    # helleres Blau wie im Tisch-7-Video ("13,50 Euro"): oben fast weiss, Mitte himmelblau
    "hellblau": dict(glow=(110, 190, 255), grad=[(235, 246, 255), (95, 180, 255), (35, 125, 245)]),
}
GLOW = {  # (Farbe, [(Radius, Stärke), ...])
    False: ((255, 248, 230), [(5, 0.45), (16, 0.40), (40, 0.28)]),
    True: (ACCENTS["blau"]["glow"], [(6, 0.70), (18, 0.65), (45, 0.50)]),
}
GRAD = {  # Glanzverlauf oben -> Mitte -> unten
    False: [(255, 255, 255), (255, 255, 255), (222, 228, 240)],
    True: ACCENTS["blau"]["grad"],
}
EDGE_ALPHA = 0.75            # helle Lichtkante oben an jedem Buchstaben
SHADOW_ALPHA = 215
SHADOW_OFF = (0, 9)
SHADOW_BLUR = 7
HALO = (24, 0.50)          # weiter dunkler Halo -> Glow hebt sich auch auf hellem Hintergrund ab
SWEEP_DUR = 16               # Frames (30er Basis) für den Glanzstreifen
SWEEP_DELAY = 2              # nach Ende des Einflugs
SWEEP_ALPHA = 0.9


def ease_out(t):
    return 1 - (1 - t) ** 3


def _mask(text, yellow):
    f = FY if yellow else FW
    track = (TRACK_YELLOW if yellow else TRACK_WHITE) * f.size
    x, pos = 0.0, []
    for ch in text:
        pos.append(x)
        x += f.getlength(ch) + track
    width = int(x - track) + 1
    asc, desc = f.getmetrics()
    m = Image.new("L", (width + 2 * PAD, asc + desc + 2 * PAD), 0)
    d = ImageDraw.Draw(m)
    for ch, px in zip(text, pos):
        d.text((PAD + px, PAD), ch, font=f, fill=255)
    if yellow and YELLOW_SQUEEZE != 1:
        width = int(width * YELLOW_SQUEEZE)
        m = m.resize((width + 2 * PAD, m.height), Image.LANCZOS)
    return m, width, asc


def _layer(color, alpha_img):
    im = Image.new("RGBA", alpha_img.size, tuple(color) + (0,))
    im.putalpha(alpha_img)
    return im


def _scale(a, k):
    return a.point(lambda v: min(255, int(v * k)))


def glow_sprite(text, yellow):
    m, width, asc = _mask(text, yellow)
    size = m.size
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    # 1) weicher dunkler Schatten (Lesbarkeit)
    sh = Image.new("L", size, 0)
    sh.paste(m, SHADOW_OFF)
    out = Image.alpha_composite(out, _layer((0, 0, 0), _scale(sh.filter(ImageFilter.GaussianBlur(SHADOW_BLUR)), SHADOW_ALPHA / 255)))
    out = Image.alpha_composite(out, _layer((0, 0, 0), _scale(m.filter(ImageFilter.GaussianBlur(HALO[0])), HALO[1])))
    # 2) Bloom in mehreren Radien
    gcol, radii = GLOW[yellow]
    for r, k in radii:
        out = Image.alpha_composite(out, _layer(gcol, _scale(m.filter(ImageFilter.GaussianBlur(r)), k)))
    # 3) Füllung mit Glanzverlauf (über die Buchstabenhöhe)
    bbox = m.getbbox()
    top, bot = bbox[1], bbox[3]
    y = np.clip((np.arange(size[1]) - top) / max(1, bot - top), 0, 1)
    c0, c1, c2 = (np.array(c, float) for c in GRAD[yellow])
    col = np.where(y[:, None] < 0.45, c0 + (c1 - c0) * (y[:, None] / 0.45), c1 + (c2 - c1) * ((y[:, None] - 0.45) / 0.55))
    grad = np.repeat(col[:, None, :], size[0], axis=1).astype(np.uint8)
    fill = Image.fromarray(grad, "RGB").convert("RGBA")
    fill.putalpha(m)
    out = Image.alpha_composite(out, fill)
    # 4) Lichtkante: Maske minus nach unten verschobene Maske -> obere Kanten leuchten
    shifted = Image.new("L", size, 0)
    shifted.paste(m, (0, 4))
    edge = ImageChops.subtract(m, shifted).filter(ImageFilter.GaussianBlur(1.2))
    out = Image.alpha_composite(out, _layer((255, 255, 255), _scale(edge, EDGE_ALPHA)))
    return dict(img=out, mask=np.asarray(m, np.float32) / 255, width=width, asc=asc)


def sweep_layer(sp, u):
    """Diagonaler Glanzstreifen, u = 0..1 Fortschritt."""
    m = sp["mask"]
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w]
    diag = xx + (yy - h / 2) * 0.45
    span = w + h
    c = -0.2 * span + u * 1.4 * span
    band = np.exp(-((diag - c) / (0.09 * span + 25)) ** 2)
    a = (band * m * SWEEP_ALPHA * 255).astype(np.uint8)
    return _layer((255, 255, 255), Image.fromarray(a, "L"))


def layout(seg):
    chunks = seg[0]
    top = seg[2] * H if len(seg) > 2 else TOP_Y   # optionale Position pro Segment (Anteil der Bildhöhe)
    lines = {}
    for c in chunks:
        lines.setdefault(c[2], []).append(c)
    placed, baseline = [], top
    for li in sorted(lines):
        items = lines[li]
        has_y = any(c[3] for c in items)
        all_y = all(c[3] for c in items)
        if li == 0:
            baseline += (S_YELLOW * 0.72) if all_y else S_WHITE * 0.72
        else:
            baseline += S_WHITE * (0.92 if has_y else LINE_STEP)
        sprites = [glow_sprite(c[1], c[3]) for c in items]
        space = S_WHITE * 0.18
        total = sum(s["width"] for s in sprites) + space * (len(items) - 1)
        x = (W - total) / 2
        for c, sp in zip(items, sprites):
            dy = S_WHITE * 0.06 if (c[3] and not all_y) else 0
            placed.append(dict(sp=sp, x=x - PAD, y=baseline - sp["asc"] - PAD + dy, t_in=c[0], line=li))
            x += sp["width"] + space
    for k, p in enumerate(sorted(placed, key=lambda p: p["t_in"])):
        p["off"] = OFFSETS[min(k, len(OFFSETS) - 1)]
    return placed


def render_frames(segments, outdir, nframes):
    segs = [(layout(s), s[1]) for s in segments]
    cache = {}
    for n in range(nframes):
        t30 = n * 30.0 / FPS
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for items, t_out in segs:
            for p in items:
                if t30 < p["t_in"] - IN_LEAD:
                    continue
                a, blur, dx, dy = 1.0, 0.0, 0.0, 0.0
                t = (t30 - p["t_in"] + IN_LEAD) / IN_DUR
                if t < 1:
                    e = ease_out(t)
                    a, blur = min(1.0, 0.2 + t * 2.0), IN_BLUR * (1 - e)
                    dx, dy = p["off"][0] * (1 - e), p["off"][1] * (1 - e)
                os_ = t_out + p["line"] * OUT_STAGGER
                if t30 >= os_:
                    u = (t30 - os_) / OUT_DUR
                    if u >= 1:
                        continue
                    a *= 1 - u
                    blur = max(blur, OUT_BLUR * u)
                img = p["sp"]["img"]
                s0 = p["t_in"] - IN_LEAD + IN_DUR + SWEEP_DELAY
                su = (t30 - s0) / SWEEP_DUR
                if 0 <= su < 1 and blur < 0.5:
                    img = Image.alpha_composite(img, sweep_layer(p["sp"], su))
                r = round(blur)
                if r > 0:
                    key = (id(p["sp"]), r)
                    if key not in cache:
                        cache[key] = img.filter(ImageFilter.GaussianBlur(r))
                    img = cache[key]
                if a < 1:
                    img = img.copy()
                    img.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
                frame.alpha_composite(img, (int(p["x"] + dx), int(p["y"] + dy)))
        frame.save(os.path.join(outdir, f"s_{n:05d}.png"))


def lade_schriften(name):
    fonts = []
    for (pfad, wght), size in zip(SCHRIFTEN[name], (S_WHITE, S_YELLOW)):
        if not os.path.exists(pfad):    # bewusst kein stiller Ersatz
            raise SystemExit(f"Schrift fehlt: {pfad}\nAusserhalb von Windows --schrift original benutzen.")
        f = ImageFont.truetype(pfad, size)
        if wght:
            f.set_variation_by_axes([wght])
        print("Schrift:", *f.getname())
        fonts.append(f)
    return fonts


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("timeline"); ap.add_argument("video"); ap.add_argument("ausgabe")
    ap.add_argument("--akzent", choices=ACCENTS, default="blau")
    ap.add_argument("--schrift", choices=SCHRIFTEN, default="video")
    a = ap.parse_args()
    FW, FY = lade_schriften(a.schrift)
    GLOW[True] = (ACCENTS[a.akzent]["glow"], GLOW[True][1])
    GRAD[True] = ACCENTS[a.akzent]["grad"]
    segmente = runpy.run_path(a.timeline)["SEGMENTS"]
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", a.video]).decode().strip())
    tmp = tempfile.mkdtemp(prefix="untertitel_")
    try:
        render_frames(segmente, tmp, int(dur * FPS))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-framerate", str(FPS),
                        "-i", os.path.join(tmp, "s_%05d.png"), "-filter_complex",
                        f"[0:v]scale={W}:{H},fps={FPS}[b];[b][1:v]overlay=0:0:eof_action=pass[v]",
                        "-map", "[v]", "-map", "0:a?", "-t", str(dur), "-c:v", "libx264", "-crf", "16",
                        "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", a.ausgabe], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("fertig:", a.ausgabe)

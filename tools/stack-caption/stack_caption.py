#!/usr/bin/env python3
"""Premium Stack Caption – brennt Wort-für-Wort-Stack-Captions in ein Video.

Look: fette weiße Sans (Montserrat 800) + gelbes Akzentwort in kondensierter
Serif-Kursive (Playfair Display 900 Italic), extrem enger Zeilenabstand,
weicher Schatten. Wörter blenden mit Blur + Slide (Ease-Out) ein, Zeilen
blenden gestaffelt von oben nach unten aus; das Akzentwort bleibt am längsten.

Aufruf:
  python3 stack_caption.py input.mp4 captions.json output.mp4 --fonts DIR

captions.json:
  {"blocks": [
     {"out": 2.15, "lines": [
        [["Ich", 0.20], ["möchte", 0.60]],
        [["Chef", 1.50, "accent"], ["sprechen.", 1.70]] ]} ]}
  Jedes Wort: [text, startzeit_s, optional "accent", optional richtung "up|left|right"]
"""
import argparse, glob, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------- Stil (Werte für 1080 px Breite; skaliert automatisch) ----------
SANS_SIZE = 84
ACCENT_SIZE = 108
ACCENT_SQUEEZE = 0.84        # horizontale Kondensierung der Serif
ACCENT_COLOR = (255, 229, 0)
TEXT_COLOR = (255, 255, 255)
TRACKING = -0.02             # em
WORD_GAP = 0.24              # em der Sans
LEADING = 0.80               # Zeilenschritt relativ zur Sans-Größe
ACCENT_LEADING = 0.86        # Zeilenschritt, wenn die Zeile ein Akzentwort hat
SHADOW_ALPHA = 0.40
SHADOW_BLUR = 14
CENTER_Y = 0.665             # vertikale Mitte des Blocks (Anteil der Höhe)
IN_DUR = 0.24                # s
IN_OFFSET = 52               # px
IN_BLUR = 16                 # px
OUT_DUR = 0.18
OUT_STAGGER = 0.08
OUT_BLUR = 12


def ease_out(t):             # ~ cubic-bezier(0.16,1,0.3,1)
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 4


def ease_in(t):
    t = min(max(t, 0.0), 1.0)
    return t * t


def find_font(fonts_dir, pattern):
    hits = glob.glob(os.path.join(fonts_dir, "**", pattern), recursive=True)
    if not hits:
        sys.exit(f"Font nicht gefunden: {pattern} in {fonts_dir}")
    return hits[0]


class Word:
    def __init__(self, text, start, accent, direction, fonts, scale):
        self.text, self.start, self.accent = text, start, accent
        self.direction = direction or "up"
        font = fonts["accent" if accent else "sans"]
        size = (ACCENT_SIZE if accent else SANS_SIZE) * scale
        color = ACCENT_COLOR if accent else TEXT_COLOR
        self.sprite, self.width, self.asc = render_word(text, font, size, color, accent, scale)
        self._blur_cache = {}

    def blurred(self, r):
        r = int(round(r))
        if r <= 0:
            return self.sprite
        if r not in self._blur_cache:
            self._blur_cache[r] = self.sprite.filter(ImageFilter.GaussianBlur(r))
        return self._blur_cache[r]


def render_word(text, font_path, size, color, accent, scale):
    font = ImageFont.truetype(font_path, int(round(size)))
    track = TRACKING * size if not accent else 0
    # Zeichenweise mit Tracking setzen
    widths = [font.getlength(c) for c in text]
    w = int(sum(widths) + track * (len(text) - 1)) + 4
    asc, desc = font.getmetrics()
    pad = int(SHADOW_BLUR * scale * 3)
    h = asc + desc
    glyph = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(glyph)
    x = 0.0
    for c, cw in zip(text, widths):
        d.text((x, 0), c, font=font, fill=255)
        x += cw + track
    if accent:
        glyph = glyph.resize((max(1, int(w * ACCENT_SQUEEZE)), h), Image.LANCZOS)
        w = glyph.width
    # Sprite mit Schatten
    W, H = w + 2 * pad, h + 2 * pad
    shadow = Image.new("L", (W, H), 0)
    shadow.paste(glyph, (pad, pad + int(3 * scale)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(SHADOW_BLUR * scale))
    sprite = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sprite.putalpha(shadow.point(lambda v: int(v * SHADOW_ALPHA)))
    fill = Image.new("RGBA", (W, H), color + (255,))
    mask = Image.new("L", (W, H), 0)
    mask.paste(glyph, (pad, pad))
    sprite = Image.composite(fill, sprite, mask)
    # Halbtransparente Kanten sauber über den Schatten legen
    sprite.info["pad"] = pad
    return sprite, w, asc


def build(blocks_json, fonts, scale):
    blocks = []
    for b in blocks_json["blocks"]:
        lines = []
        for line in b["lines"]:
            words = []
            for item in line:
                text, start = item[0], float(item[1])
                accent = "accent" in item[2:]
                direction = next((x for x in item[2:] if x in ("up", "left", "right")), None)
                words.append(Word(text, start, accent, direction, fonts, scale))
            lines.append(words)
        blocks.append({"out": float(b["out"]), "lines": lines, "stagger": OUT_STAGGER})
    # Ausblendung muss fertig sein, bevor der nächste Block startet
    for cur, nxt in zip(blocks, blocks[1:]):
        nxt_start = min(w.start for l in nxt["lines"] for w in l)
        n = len(cur["lines"])
        cur["out"] = min(cur["out"], nxt_start - OUT_DUR - 0.02)
        room = nxt_start - 0.02 - OUT_DUR - cur["out"]
        cur["stagger"] = max(0.0, min(OUT_STAGGER, room / max(1, n)))
    return blocks


def draw_block(canvas, block, t, W, H, scale):
    lines = block["lines"]
    first = min(w.start for l in lines for w in l)
    if t < first - 0.01 or t > block["out"] + block["stagger"] * len(lines) + OUT_DUR:
        return
    gap = WORD_GAP * SANS_SIZE * scale
    steps = [(ACCENT_LEADING * ACCENT_SIZE if any(w.accent for w in l) else LEADING * SANS_SIZE) * scale
             for l in lines]
    total = sum(steps)
    y = H * CENTER_Y - total / 2
    for li, line in enumerate(lines):
        step = steps[li]
        baseline = y + step * 0.82
        y += step
        # Ausblenden gestaffelt; Akzent-Zeile zuletzt
        order = li
        if any(w.accent for w in line):
            order = len(lines)
        out_t = (t - (block["out"] + order * block["stagger"])) / OUT_DUR
        out_p = ease_in(out_t) if out_t > 0 else 0.0
        if out_p >= 1:
            continue
        # sichtbare Breite (Zeile zentriert sich weich nach, während Wörter dazukommen)
        progs = [ease_out((t - w.start) / IN_DUR) if t >= w.start else 0.0 for w in line]
        width = 0.0
        for i, (w, p) in enumerate(zip(line, progs)):
            width += (w.width + (gap if i > 0 else 0)) * p
        x = W / 2 - width / 2
        for i, (w, p) in enumerate(zip(line, progs)):
            if i > 0:
                x += gap * p
            if p <= 0:
                continue
            alpha = p * (1 - out_p)
            blur = IN_BLUR * scale * (1 - p) + OUT_BLUR * scale * out_p
            off = IN_OFFSET * scale * (1 - p)
            dx, dy = {"up": (0, off), "left": (-off, 0), "right": (off, 0)}[w.direction]
            spr = w.blurred(blur)
            if alpha < 1:
                a = spr.getchannel("A").point(lambda v, a=alpha: int(v * a))
                spr = spr.copy()
                spr.putalpha(a)
            pad = w.sprite.info["pad"]
            px = int(round(x + dx - pad))
            py = int(round(baseline - w.asc + dy - pad))
            canvas.alpha_composite(spr, (px, py)) if px >= 0 and py >= 0 else canvas.paste(spr, (px, py), spr)
            x += w.width * p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("captions"); ap.add_argument("output")
    ap.add_argument("--fonts", required=True)
    ap.add_argument("--crf", default="16")
    a = ap.parse_args()

    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                     "stream=width,height,r_frame_rate", "-of", "csv=p=0", a.input]).decode().strip()
    W, H, rate = probe.split(",")
    W, H = int(W), int(H)
    num, den = map(int, rate.split("/"))
    fps = num / den
    scale = W / 1080
    fonts = {"sans": find_font(a.fonts, "montserrat-latin-800-normal.woff"),
             "accent": find_font(a.fonts, "playfair-display-latin-900-italic.woff")}
    blocks = build(json.load(open(a.captions, encoding="utf-8")), fonts, scale)

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.input, "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                            "-s", f"{W}x{H}", "-r", rate, "-i", "-", "-i", a.input,
                            "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "slow", "-crf", a.crf,
                            "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", a.output],
                           stdin=subprocess.PIPE)
    n, fsize = 0, W * H * 4
    while True:
        raw = dec.stdout.read(fsize)
        if len(raw) < fsize:
            break
        frame = Image.frombuffer("RGBA", (W, H), raw, "raw", "RGBA", 0, 1).copy()
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        t = n / fps
        for b in blocks:
            draw_block(overlay, b, t, W, H, scale)
        frame.alpha_composite(overlay)
        enc.stdin.write(frame.tobytes())
        n += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    print(f"{n} Frames gerendert -> {a.output}")


if __name__ == "__main__":
    main()

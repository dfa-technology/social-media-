#!/usr/bin/env python3
"""TikTok-"Classic"-Textbox (weiße Box pro Zeile, schwarze TikTok Sans SemiBold)
als statisches Overlay auf ein Video oder Bild legen.

Werte aus Referenz (wearebrand.io, 1080x1920) ausgemessen:
  Schrift TikTok Sans 600, 54 px, Schwarz auf Weiß (deckend)
  Zeilenhöhe 72 px, Innenabstand links/rechts 30 px, Eckenradius 16 px
  jede Zeile eigene Box, zentriert; Zeilenboxen gehen nahtlos ineinander über
  erster Block beginnt bei 13 % der Höhe, Abstand zwischen Blöcken ca. 95 px

Aufruf:
  python3 tiktok_text.py in.mp4 out.mp4 --fonts DIR --block 'Zeile 1|Zeile 2' --block 'Me:'
  (Bild statt Video geht auch: in.png out.png)
"""
import argparse, glob, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

SIZE, LINE_H, PAD_X, RADIUS = 54, 72, 30, 16
TOP, BLOCK_GAP = 0.13, 95
TEXT, BOX = (0, 0, 0, 255), (255, 255, 255, 255)


def render_overlay(W, H, blocks, font_path):
    s = W / 1080
    font = ImageFont.truetype(font_path, round(SIZE * s))
    lh, px, r = LINE_H * s, PAD_X * s, RADIUS * s
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = TOP * H
    for lines in blocks:
        widths = [font.getlength(t) for t in lines]
        # Boxen (pro Zeile), überlappen leicht, damit sie verschmelzen
        for i, w in enumerate(widths):
            x0, x1 = W / 2 - w / 2 - px, W / 2 + w / 2 + px
            y0, y1 = y + i * lh, y + (i + 1) * lh
            d.rounded_rectangle((x0, y0 - (2 if i else 0), x1, y1 + (2 if i < len(lines) - 1 else 0)),
                                radius=r, fill=BOX)
        for i, (t, w) in enumerate(zip(lines, widths)):
            d.text((W / 2, y + i * lh + lh / 2), t, font=font, fill=TEXT, anchor="mm")
        y += len(lines) * lh + BLOCK_GAP * s
    return ov


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("output")
    ap.add_argument("--fonts", required=True)
    ap.add_argument("--block", action="append", required=True, help="Zeilen mit | trennen")
    a = ap.parse_args()
    hits = glob.glob(os.path.join(a.fonts, "**", "tiktok-sans-latin-600-normal.woff"), recursive=True)
    if not hits:
        sys.exit("TikTok Sans 600 nicht gefunden (npm pack @fontsource/tiktok-sans)")
    blocks = [b.split("|") for b in a.block]

    if a.input.lower().endswith((".png", ".jpg", ".jpeg")):
        im = Image.open(a.input).convert("RGBA")
        im.alpha_composite(render_overlay(im.width, im.height, blocks, hits[0]))
        im.convert("RGB").save(a.output)
        return
    W, H = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                             "stream=width,height", "-of", "csv=p=0", a.input]).decode().split(","))
    ovp = a.output + ".overlay.png"
    render_overlay(W, H, blocks, hits[0]).save(ovp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.input, "-i", ovp, "-filter_complex", "overlay=0:0",
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "copy", a.output], check=True)
    os.remove(ovp)


if __name__ == "__main__":
    main()

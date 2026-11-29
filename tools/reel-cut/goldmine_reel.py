#!/usr/bin/env python3
"""Goldmine-Reel (Laptop-Scroll-Demo im Stil des Inspo-Reels).

Schneidet aus 1080x1920-Proxys der Rohclips + "Reel-Schnitt2" ein ~55 s Reel:
schnelle Schnitte (1-2 s), wechselnde Handkamera-Winkel, Serif-Hook oben
(Instrument Serif, Akzent kursiv) und ein Loop zurueck zum ersten Bild.

Aufruf:
  python3 goldmine_reel.py --src DIR --fonts DIR --out reel.mp4
  DIR muss IMG_62xx.mp4 (Proxys, 1080x1920/30fps) und schnitt2.mov enthalten.
"""
import argparse, os, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30

# (Quelle, Start s, Dauer s, Notiz)
SHOTS = [
    # Hook – Hero aus mehreren Winkeln
    ("IMG_6292", 0.0, 1.4, "Hero"),
    ("IMG_6264", 1.0, 0.9, "Hero Winkel 2"),
    ("IMG_6292", 2.4, 1.2, "DIE GOLDMINE Overlay"),
    ("IMG_6293", 2.8, 1.6, "Hero baut sich auf"),
    ("IMG_6290", 0.5, 1.4, "Hero schraeg"),
    # Scroll durch die hellen Sektionen
    ("IMG_6290", 4.2, 1.8, "Scroll in Weiss"),
    ("IMG_6286", 7.0, 1.6, "Gold und Silber"),
    ("IMG_6293", 18.5, 1.6, "Ihr Stueck"),
    ("IMG_6294", 6.8, 1.4, "Leistungsliste"),
    ("IMG_6290", 8.0, 1.6, "Besondere Stuecke"),
    ("IMG_6286", 11.8, 1.5, "Galerie"),
    ("IMG_6294", 10.0, 1.8, "Unsere Welt"),
    # Produktwelt (dunkel)
    ("schnitt2", 10.6, 2.2, "Goldschmuck"),
    ("schnitt2", 15.2, 2.0, "Silberbesteck"),
    ("IMG_6279", 0.3, 2.0, "Barren dreht"),
    ("IMG_6287", 2.0, 1.5, "Barren Winkel 2"),
    ("IMG_6281", 0.5, 2.0, "Diamanten"),
    ("schnitt2", 30.6, 2.4, "Luxusuhren"),
    ("IMG_6280", 2.5, 2.2, "Ring"),
    ("schnitt2", 36.0, 1.5, "Ring Winkel 2"),
    # Rest der Seite
    ("schnitt2", 39.4, 2.4, "Alles in Bewegung"),
    ("schnitt2", 42.4, 1.8, "Ein Ring. Ihre Idee"),
    ("schnitt2", 44.3, 1.6, "So funktioniert der Ankauf"),
    ("schnitt2", 45.7, 1.8, "Die Goldmine in Rodgau"),
    ("schnitt2", 47.5, 2.2, "Kundenstimmen"),
    ("schnitt2", 49.9, 1.6, "Ihre Anfrage"),
    ("schnitt2", 51.6, 1.6, "Haeufige Fragen"),
    ("schnitt2", 54.5, 1.5, "Footer"),
    # Outro + Loop
    ("IMG_6264", 4.0, 1.1, "DIE GOLDMINE Splash"),
    ("IMG_6264", 6.0, 2.0, "Hero + CTA"),
    ("IMG_6286", 0.5, 2.0, "Hero + CTA"),
    ("IMG_6292", 0.0, 1.6, "Loop zum Anfang"),
]

# Texte: (Start, Ende, [Zeilen]); Zeile = Liste aus (Text, kursiv?)
TEXTS = [
    (0.0, 3.5, [[("POV: Deine Website ist", False)],
                [("endlich ", False), ("Gold wert.", True)]]),
]


def total_len():
    return sum(s[2] for s in SHOTS)


def render_text(lines, fonts, path):
    reg = ImageFont.truetype(os.path.join(fonts, "InstrumentSerif-normal.ttf"), 88)
    ita = ImageFont.truetype(os.path.join(fonts, "InstrumentSerif-italic.ttf"), 88)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lh, y = 92, int(H * 0.135)
    for line in lines:
        widths = [d.textlength(t, font=ita if it else reg) for t, it in line]
        x = (W - sum(widths)) / 2
        for (t, it), w in zip(line, widths):
            d.text((x, y), t, font=ita if it else reg, fill=(255, 255, 255, 255))
            x += w
        y += lh
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shadow.putalpha(img.split()[3].point(lambda a: int(a * 0.55)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    out = Image.alpha_composite(shadow, img)
    out.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--fonts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cta", action="append", default=[],
                    help="optionaler End-Text 'Zeile1|Zeile2' (Teil in *..* = kursiv)")
    a = ap.parse_args()

    texts = list(TEXTS)
    T = total_len()
    for c in a.cta:
        lines = []
        for raw in c.split("|"):
            parts, it = [], False
            for i, seg in enumerate(raw.split("*")):
                if seg:
                    parts.append((seg, i % 2 == 1))
            lines.append(parts)
        texts.append((T - 5.6, T - 1.6, lines))

    # jeder Shot = eigener Input mit schnellem Seek
    inputs = []
    for name, ss, dur, _ in SHOTS:
        f = "schnitt2.mov" if name == "schnitt2" else name + ".mp4"
        inputs += ["-ss", f"{ss}", "-t", f"{dur + 0.2}", "-i", os.path.join(a.src, f)]
    n_vid = len(SHOTS)
    pngs = []
    for i, (_, _, lines) in enumerate(texts):
        p = os.path.join(os.path.dirname(os.path.abspath(a.out)), f"_text{i}.png")
        render_text(lines, a.fonts, p)
        pngs.append(p)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", p]

    fc, labels = [], []
    for k, (name, ss, dur, _) in enumerate(SHOTS):
        fc.append(
            f"[{k}:v]trim=duration={dur},setpts=PTS-STARTPTS,"
            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"fps={FPS},format=yuv420p[s{k}]")
        labels.append(f"[s{k}]")
    fc.append("".join(labels) + f"concat=n={len(SHOTS)}:v=1:a=0[cat]")
    # Look: etwas mehr Kontrast, warm, Vignette – wie im Inspo
    fc.append("[cat]eq=contrast=1.08:saturation=1.08:gamma=0.97,"
              "colorbalance=rs=0.03:bs=-0.03:rm=0.02:bm=-0.02,"
              "vignette=PI/5[g]")
    last = "g"
    for i, (t0, t1, _) in enumerate(texts):
        fi = n_vid + i
        fc.append(f"[{fi}:v]format=rgba,trim=duration={T},"
                  f"fade=t=in:st={t0}:d=0.15:alpha=1,"
                  f"fade=t=out:st={t1 - 0.15}:d=0.15:alpha=1[t{i}]")
        fc.append(f"[{last}][t{i}]overlay=0:0:enable='between(t,{t0},{t1})'[o{i}]")
        last = f"o{i}"
    fc.append(f"[{last}]format=yuv420p[vout]")

    cmd = ["ffmpeg", "-v", "error", "-y", *inputs,
           "-f", "lavfi", "-t", f"{T}", "-i", "anullsrc=r=48000:cl=stereo",
           "-filter_complex", ";".join(fc),
           "-map", "[vout]", "-map", f"{n_vid + len(pngs)}:a",
           "-t", f"{T}", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
           "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", a.out]
    print(f"Laenge: {T:.1f}s, {len(SHOTS)} Shots")
    subprocess.run(cmd, check=True)
    for p in pngs:
        os.remove(p)


if __name__ == "__main__":
    main()

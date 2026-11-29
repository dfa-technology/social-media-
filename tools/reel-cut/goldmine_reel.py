#!/usr/bin/env python3
"""Goldmine-Reel v2 – Laptop-Scroll-Demo, Reihenfolge wie Reel-Schnitt 1/2.

Logik: Die Website wird von oben nach unten gezeigt. Sobald beim Scrollen ein
Produkt erscheint (Barren, Diamanten, Ring), wird auf dessen eigene
Praesentations-Aufnahme geschnitten. Rohclips werden vorher mit stabilize.py
beruhigt; Scroll-Passagen, die nur in Reel-Schnitt2 existieren, kommen von dort.
Look wie im Inspo: Serif-Hook oben, Winkelwechsel am Anfang, ruhiges Material.

Aufruf:
  python3 goldmine_reel.py --stab DIR --schnitt2 schnitt2.mov --fonts DIR --out reel.mp4
"""
import argparse, os, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 60
F = 1 / 60  # ein Frame

# (Quelle, Start s in Quelle, Dauer s in Quelle, Tempo, Notiz)
# Quelle "s2" = Reel-Schnitt2, sonst stabilisierter Clip (Start relativ zum
# stabilisierten Ausschnitt, siehe Kommentar mit Original-Zeit).
SHOTS = [
    ("IMG_6288", 0.05, 0.55, 1.0, "Splash DIE GOLDMINE (orig 3.45-4.0)"),
    ("IMG_6288", 0.60, 1.60, 2.5, "Lade-Animation, Speed-Ramp (orig 4.0-5.6)"),
    ("IMG_6288", 2.20, 1.30, 1.0, "Hero erscheint (orig 5.6-6.9)"),
    ("IMG_6290", 0.10, 4.60, 1.0, "Winkelwechsel, Scroll bis Leistungen (orig 4.0-8.6)"),
    ("IMG_6294", 0.10, 2.10, 1.0, "Besondere Stuecke -> Unsere Welt (orig 8.4-10.5)"),
    ("s2", 10.6 + F, 10.35 - 2 * F, 1.0, "Goldschmuck -> Silber -> Barren (Scroll)"),
    ("IMG_6287", 0.10, 3.50, 1.0, "Barren-Praesentation (orig 0.8-4.3)"),
    ("IMG_6279", 0.10, 2.00, 1.0, "Barren zweiter Winkel (orig 0.3-2.3)"),
    ("s2", 24.55 + F, 1.0 - 2 * F, 1.0, "Scroll zu den Diamanten"),
    ("IMG_6281", 0.10, 4.70, 1.0, "Diamanten-Praesentation (orig 0.9-5.6)"),
    ("s2", 30.35 + F, 4.95 - 2 * F, 1.0, "Luxusuhren -> Schmuck & Gravuren (Scroll)"),
    ("IMG_6280", 0.10, 4.30, 1.0, "Ring-Praesentation (orig 0.1-4.4)"),
    ("s2", 39.7167 + F, 16.85, 1.0, "Alles in Bewegung bis Footer (Scroll)"),
]

HOOK = [[("POV: Deine Website ist", False)], [("endlich ", False), ("Gold wert.", True)]]
CTA = [[("Bereit für eine Website,", False)], [("die ", False), ("Gold wert", True), (" ist?", False)]]


def out_len(s):
    return s[2] / s[3]


def render_text(lines, fonts, path):
    reg = ImageFont.truetype(os.path.join(fonts, "InstrumentSerif-normal.ttf"), 88)
    ita = ImageFont.truetype(os.path.join(fonts, "InstrumentSerif-italic.ttf"), 88)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = int(H * 0.135)
    for line in lines:
        ws = [d.textlength(t, font=ita if it else reg) for t, it in line]
        x = (W - sum(ws)) / 2
        for (t, it), w in zip(line, ws):
            d.text((x, y), t, font=ita if it else reg, fill=(255, 255, 255, 255))
            x += w
        y += 92
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(img.split()[3].point(lambda a: int(a * 0.55)))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    Image.alpha_composite(sh, img).save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stab", required=True)
    ap.add_argument("--schnitt2", required=True)
    ap.add_argument("--fonts", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    T = sum(out_len(s) for s in SHOTS)
    texts = [(0.0, 3.0, HOOK), (T - 3.6, T, CTA)]

    inputs, fc, labels = [], [], []
    for k, (src, ss, dur, sp, _) in enumerate(SHOTS):
        path = a.schnitt2 if src == "s2" else os.path.join(a.stab, src + ".mp4")
        inputs += ["-ss", f"{ss:.4f}", "-t", f"{dur + 0.1:.4f}", "-i", path]
        fc.append(f"[{k}:v]trim=duration={dur:.4f},setpts=(PTS-STARTPTS)/{sp},"
                  f"scale={W}:{H},fps={FPS},setsar=1,format=yuv420p[s{k}]")
        labels.append(f"[s{k}]")
    fc.append("".join(labels) + f"concat=n={len(SHOTS)}:v=1:a=0[cat]")
    fc.append("[cat]eq=contrast=1.05:saturation=1.05,"
              "colorbalance=rs=0.02:bs=-0.02,vignette=PI/6[g]")
    last, pngs = "g", []
    base = os.path.dirname(os.path.abspath(a.out))
    for i, (t0, t1, lines) in enumerate(texts):
        p = os.path.join(base, f"_text{i}.png")
        render_text(lines, a.fonts, p)
        pngs.append(p)
        fi = len(SHOTS) + i
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{T:.3f}", "-i", p]
        fc.append(f"[{fi}:v]format=rgba,fade=t=in:st={t0}:d=0.2:alpha=1,"
                  f"fade=t=out:st={t1 - 0.2:.3f}:d=0.2:alpha=1[t{i}]")
        fc.append(f"[{last}][t{i}]overlay=0:0:enable='between(t,{t0},{t1:.3f})'[o{i}]")
        last = f"o{i}"
    fc.append(f"[{last}]format=yuv420p[vout]")
    ai = len(SHOTS) + len(texts)
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs,
           "-f", "lavfi", "-t", f"{T:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
           "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", f"{ai}:a",
           "-t", f"{T:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
           "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", a.out]
    print(f"Laenge: {T:.2f}s, {len(SHOTS)} Shots")
    subprocess.run(cmd, check=True)
    for p in pngs:
        os.remove(p)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Goldmine-Reel v3 – Laptop-Scroll-Demo, Reihenfolge wie Reel-Schnitt 1/2.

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
# iPhone-HDR (HLG/BT.2020) korrekt nach SDR (BT.709) – sonst grau und farblos
HDR2SDR = ("zscale=tin=arib-std-b67:pin=bt2020:min=2020_ncl:rin=limited:t=linear:npl=100,"
           "format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")
BAR_IN, BAR_OUT = 0.12, 6.08  # stab-Zeit in IMG_6279 (per Phasenvergleich bestimmt)
F = 1 / 60  # ein Frame

# (Quelle, Start s in Quelle, Dauer s in Quelle, Tempo, Notiz)
# Schnittkanten von Reel-Schnitt2 in ffmpeg-Zeit: 10.583, 20.933, 24.533, 25.533,
# 30.333, 35.30, 39.70 – je 2 Frames Abstand, damit kein Fremdframe mitrutscht.
# Quelle "s2" = Reel-Schnitt2, sonst stabilisierter Clip (Start relativ zum
# stabilisierten Ausschnitt, siehe Kommentar mit Original-Zeit).
SHOTS = [
    ("IMG_6288", 0.10, 0.50, 1.0, "Splash DIE GOLDMINE (orig 3.5-4.0, nach Text-Einblendung)"),
    ("IMG_6288", 0.60, 1.62, 3.0, "Lade-Animation, Speed-Ramp 3x = gleichmaessige Frameschritte (orig 4.0-5.6)"),
    ("IMG_6288", 2.22, 1.28, 1.0, "Hero, ohne Zoom (orig 5.6-6.9)"),
    ("IMG_6290", 0.10, 6.60, 1.0, "ein Winkel: Scroll bis Unsere Welt (orig 4.0-10.6)"),
    ("s2", 10.5833 + 2 * F, 10.35 - 4 * F, 1.0, "Goldschmuck -> Silber -> Barren steht aufrecht"),
    # Barren wie beim Ring als Match-Cut: Einstieg in IMG_6279 in exakt derselben
    # aufrechten Stellung wie am Ende des Scrolls, Animation laeuft natuerlich weiter
    # (inkl. der Website-eigenen Ueberblendung), Ausstieg in exakt derselben liegenden
    # Stellung, mit der der Scroll zu den Diamanten beginnt.
    ("IMG_6279", BAR_IN, BAR_OUT - BAR_IN, 1.0, "Barren-Praesentation, Match-Cut rein und raus"),
    ("s2", 24.5333 + 2 * F, 1.0 - 4 * F, 1.0, "Scroll zu den Diamanten"),
    # Diamant-Video loopt alle 5,23 s; Einstieg bei gleicher Loop-Phase (orig 1.15),
    # Ausstieg bei orig 3.9 (gleiche Lage wie beim Weiterscrollen) + Zoom
    ("IMG_6281", 0.15, 2.75, 1.0, "Diamanten + Zoom (orig 1.15-3.9)"),
    ("s2", 30.3333 + 2 * F, 4.9667 - 4 * F, 1.0, "Luxusuhren -> Schmuck & Gravuren (Scroll)"),
    ("IMG_6280", 0.10, 4.30, 1.0, "Ring-Praesentation (orig 0.1-4.4)"),
    ("s2", 39.70 + 2 * F, 16.85, 1.0, "Alles in Bewegung bis Footer (Scroll)"),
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

    # exakte Frame-Zaehlung statt Zeitrundung -> keine doppelten/fehlenden Frames
    nfr = [int(round(s[2] * FPS)) for s in SHOTS]
    T = sum(n // int(s[3]) for n, s in zip(nfr, SHOTS)) / FPS
    texts = [(0.0, 3.0, HOOK), (T - 3.6, T, CTA)]

    inputs, fc, labels = [], [], []
    for k, (src, ss, dur, sp, _) in enumerate(SHOTS):
        path = a.schnitt2 if src == "s2" else os.path.join(a.stab, src + ".mp4")
        tm = HDR2SDR if src == "s2" else ""  # Reel-Schnitt2 ist iPhone-HDR
        inputs += ["-ss", f"{ss:.4f}", "-t", f"{dur + 0.2:.4f}", "-i", path]
        step = int(sp)  # Speed-Ramp nur in ganzzahligen Schritten (gleichmaessig)
        sel = f"select='not(mod(n\\,{step}))'," if step > 1 else ""
        fc.append(f"[{k}:v]{tm}trim=end_frame={nfr[k]},{sel}setpts=N/({FPS}*TB),"
                  f"scale={W}:{H},setsar=1,format=yuv420p[s{k}]")
        labels.append(f"[s{k}]")
    fc.append("".join(labels) + f"concat=n={len(SHOTS)}:v=1:a=0[cat]")
    fc.append("[cat]vignette=PI/7[g]")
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
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-color_range", "tv",
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", a.out]
    print(f"Laenge: {T:.2f}s, {len(SHOTS)} Shots")
    subprocess.run(cmd, check=True)
    for p in pngs:
        os.remove(p)


if __name__ == "__main__":
    main()

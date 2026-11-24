#!/usr/bin/env python3
"""Entfernt eingebrannte weiße Untertitel per Inpainting (Notlösung, wenn kein
sauberer Clip ohne Untertitel vorhanden ist).

Maske = fast reinweiße, ungesättigte Pixel in einer Region, zeitlich über
±WINDOW Frames vereinigt (damit auch Ein-/Ausblendungen erfasst werden),
dann leicht vergrößert und mit OpenCV (Telea) gefüllt.

Aufruf:
  python3 remove_burned_captions.py in.mp4 out.mp4 --region x,y,w,h
"""
import argparse, subprocess
import cv2
import numpy as np

WINDOW = 8
WHITE_MIN = 215
SAT_MAX = 30
DILATE = 7


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("output")
    ap.add_argument("--region", required=True, help="x,y,w,h der alten Untertitel")
    a = ap.parse_args()
    x, y, w, h = map(int, a.region.split(","))

    cap = cv2.VideoCapture(a.input)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames, masks = [], []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        roi = f[y:y + h, x:x + w]
        mn, mx = roi.min(axis=2), roi.max(axis=2)
        masks.append(((mn > WHITE_MIN) & (mx.astype(int) - mn < SAT_MAX)).astype(np.uint8))
        frames.append(f)
    H, W = frames[0].shape[:2]
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * DILATE + 1, 2 * DILATE + 1))

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                            "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", a.input,
                            "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "12",
                            "-pix_fmt", "yuv420p", "-c:a", "copy", a.output], stdin=subprocess.PIPE)
    for i, f in enumerate(frames):
        lo, hi = max(0, i - WINDOW), min(len(masks), i + WINDOW + 1)
        m = np.zeros_like(masks[0])
        for j in range(lo, hi):
            m |= masks[j]
        m = cv2.dilate(m * 255, kernel)
        roi = f[y:y + h, x:x + w]
        f[y:y + h, x:x + w] = cv2.inpaint(roi, m, 6, cv2.INPAINT_TELEA)
        enc.stdin.write(f.tobytes())
    enc.stdin.close(); enc.wait()
    print(f"{len(frames)} Frames bereinigt -> {a.output}")


if __name__ == "__main__":
    main()

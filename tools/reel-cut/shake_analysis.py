#!/usr/bin/env python3
"""Misst Kamerawackler pro Frame (Handy filmt Laptop).

Bewegung wird nur in statischen Bildbereichen gemessen (Hintergrund oben,
Tastatur unten), damit Scrollen auf dem Bildschirm nicht als Wackler zaehlt.
Pro Frame: dx, dy (px bei 1080 Breite), Rotation (Grad), Skalierung.
Ausgabe: CSV pro Clip + Liste ruhiger Abschnitte.

Aufruf: python3 shake_analysis.py OUTDIR clip1.mp4 clip2.mp4 ...
"""
import csv, os, sys
import cv2
import numpy as np

AW = 360  # Analysebreite


def analyse(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    prev = None
    rows = []
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        h, w = fr.shape[:2]
        g = cv2.cvtColor(cv2.resize(fr, (AW, int(h * AW / w))), cv2.COLOR_BGR2GRAY)
        gh = g.shape[0]
        mask = np.zeros_like(g)
        mask[: int(gh * 0.14)] = 255           # Hintergrund oben
        mask[int(gh * 0.80):] = 255            # Tastatur unten
        if prev is not None:
            pts = cv2.goodFeaturesToTrack(prev, 300, 0.01, 6, mask=mask)
            dx = dy = rot = 0.0
            sc = 1.0
            n = 0
            if pts is not None and len(pts) >= 8:
                nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None,
                                                      winSize=(21, 21), maxLevel=3)
                good0 = pts[st[:, 0] == 1]
                good1 = nxt[st[:, 0] == 1]
                n = len(good0)
                if n >= 8:
                    M, inl = cv2.estimateAffinePartial2D(good0, good1, method=cv2.RANSAC,
                                                         ransacReprojThreshold=1.5)
                    if M is not None:
                        k = 1080 / AW
                        dx, dy = M[0, 2] * k, M[1, 2] * k
                        sc = float(np.hypot(M[0, 0], M[1, 0]))
                        rot = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
            rows.append((i / fps, dx, dy, rot, sc, n))
        prev = g
        i += 1
    return fps, rows


def calm_segments(rows, fps, thr=2.5, min_len=0.6):
    """Abschnitte, in denen die Kamerabewegung (geglaettet ueber 3 Frames)
    unter thr px/Frame bleibt und keine Rotation >0.15 Grad/Frame auftritt."""
    if not rows:
        return []
    mag = np.array([np.hypot(r[1], r[2]) + 400 * abs(r[3]) * np.pi / 180 for r in rows])
    sm = np.convolve(mag, np.ones(3) / 3, mode="same")
    ok = sm < thr
    segs, start = [], None
    for idx, v in enumerate(ok):
        t = rows[idx][0]
        if v and start is None:
            start = t
        if (not v or idx == len(ok) - 1) and start is not None:
            end = t
            if end - start >= min_len:
                seg = mag[int(start * fps):int(end * fps)]
                segs.append((round(start, 2), round(end, 2), round(float(seg.mean()), 2)))
            start = None
    return segs


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for p in sys.argv[2:]:
        name = os.path.splitext(os.path.basename(p))[0]
        fps, rows = analyse(p)
        with open(os.path.join(out, name + ".csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["t", "dx", "dy", "rot", "scale", "n"])
            for r in rows:
                w.writerow([f"{r[0]:.3f}", f"{r[1]:.2f}", f"{r[2]:.2f}", f"{r[3]:.3f}",
                            f"{r[4]:.4f}", r[5]])
        print(name, "ruhig:", calm_segments(rows, fps), flush=True)


if __name__ == "__main__":
    main()

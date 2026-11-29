#!/usr/bin/env python3
"""Stabilisiert einen Ausschnitt eines Handy-Clips (Laptop-Scroll-Demo).

Kamerabewegung wird nur an statischen Bereichen gemessen (Hintergrund oben,
Tastatur unten) – Scrollen auf dem Bildschirm zaehlt nicht. Die Bahn wird
stark geglaettet (Stativ-Look), Bild leicht eingezoomt, Ausgabe 1080x1920/60fps.

Aufruf: python3 stabilize.py input.MOV start dauer output.mp4 [--zoom 1.08]
"""
import argparse, subprocess
import cv2
import numpy as np

W, H, FPS = 1080, 1920, 60
AW, AH = 360, 640


def ffread(path, ss, dur, w, h, pix):
    ch = 1 if pix == "gray" else 3
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{ss}", "-t", f"{dur}", "-i", path,
           "-vf", f"scale={w}:{h}:flags=area,fps={FPS}", "-f", "rawvideo",
           "-pix_fmt", pix, "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h * ch
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape((h, w) if ch == 1 else (h, w, ch))
    p.wait()


def measure(path, ss, dur):
    mask = np.zeros((AH, AW), np.uint8)
    mask[: int(AH * 0.15)] = 255
    mask[int(AH * 0.82):] = 255
    prev, tr = None, []
    for g in ffread(path, ss, dur, AW, AH, "gray"):
        if prev is not None:
            dx = dy = da = 0.0
            pts = cv2.goodFeaturesToTrack(prev, 400, 0.01, 5, mask=mask)
            if pts is not None and len(pts) >= 10:
                nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None,
                                                      winSize=(21, 21), maxLevel=3)
                a, b = pts[st[:, 0] == 1], nxt[st[:, 0] == 1]
                if len(a) >= 10:
                    M, _ = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC,
                                                       ransacReprojThreshold=1.0)
                    if M is not None:
                        dx, dy = M[0, 2], M[1, 2]
                        da = np.arctan2(M[1, 0], M[0, 0])
            tr.append((dx, dy, da))
        prev = g
    return np.array(tr) if tr else np.zeros((0, 3))


def smooth(x, sigma):
    if len(x) < 3:
        return x
    r = int(sigma * 3)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    xp = np.pad(x, (r, r), mode="reflect")
    return np.convolve(xp, k, mode="valid")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("ss", type=float)
    ap.add_argument("dur", type=float); ap.add_argument("out")
    ap.add_argument("--zoom", type=float, default=1.08)
    ap.add_argument("--sigma", type=float, default=60, help="Glaettung in Frames")
    a = ap.parse_args()

    d = measure(a.inp, a.ss, a.dur)
    traj = np.vstack([np.zeros(3), np.cumsum(d, axis=0)])
    sm = np.column_stack([smooth(traj[:, i], a.sigma) for i in range(3)])
    corr = sm - traj                       # Korrektur pro Frame (Analyse-px)

    bw, bh = int(round(W * a.zoom / 2) * 2), int(round(H * a.zoom / 2) * 2)
    k = bw / AW
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
         "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", a.out],
        stdin=subprocess.PIPE)
    maxc = 0.0
    for i, fr in enumerate(ffread(a.inp, a.ss, a.dur, bw, bh, "rgb24")):
        cx, cy, ca = corr[min(i, len(corr) - 1)]
        maxc = max(maxc, abs(cx * k), abs(cy * k))
        M = cv2.getRotationMatrix2D((bw / 2, bh / 2), np.degrees(ca), 1.0)
        M[0, 2] += cx * k
        M[1, 2] += cy * k
        st = cv2.warpAffine(fr, M, (bw, bh), flags=cv2.INTER_CUBIC,
                            borderMode=cv2.BORDER_REFLECT)
        x0, y0 = (bw - W) // 2, (bh - H) // 2
        enc.stdin.write(np.ascontiguousarray(st[y0:y0 + H, x0:x0 + W]).tobytes())
    enc.stdin.close()
    enc.wait()
    rest = np.hypot(*(np.diff(sm[:, :2], axis=0) * k).T)
    print(f"{a.out}: max Korrektur {maxc:.0f}px (Rand {(bw - W) // 2}px), "
          f"Restbewegung max {rest.max() if len(rest) else 0:.2f}px/Frame")


if __name__ == "__main__":
    main()
